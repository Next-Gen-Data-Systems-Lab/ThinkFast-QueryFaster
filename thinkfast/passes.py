"""Records every forward pass from inside vLLM 0.33.0: who was in it and where its time went.

vLLM loads `install` as a general plugin. It does nothing unless THINKFAST_PASSES names
the file to write. It is for one GPU and model runner V2, where the engine loop and the
model share a process. Passes the scheduler did not make (vLLM's warm-up, its fault
handling) run unrecorded. One JSON line per pass:

  pass      its number since the server started
  time      when it was scheduled, and done: when its output was back (epoch seconds)
  cpu       seconds the engine loop spent on it: schedule, launch (queue the inputs and
            the model), mask (build the reply-format masks), sample (queue the masks and
            the sampler), update (take the output in), accept (the part of update that
            advances the reply formats)
  gpu       seconds between the marks the pass leaves on the GPU's queue: between (after
            the pass before), prepare, forward, wait (the model is done and the sampling
            call has not come), logits, mask, sample
  new       number -> API response id, for the requests first seen in this pass
  requests  per request: number, tokens scheduled, tokens computed before, tokens written
            before, and whether its next token is held to the reply format (null without
            a format, false while the request still reasons)
"""

import json
import os
import time
from collections.abc import Callable, Iterator
from functools import partial, wraps
from itertools import count
from pathlib import Path


def response_id(request_id: str) -> str:
    """The id the API returned for an engine request: its endpoint's prefix and 16 hex digits.

    The engine adds a random suffix, and some endpoints a part number before it.
    """
    return "-".join(request_id.split("-")[:2])


def rows(
    scheduled: dict[str, int],
    before: dict[str, tuple[int, int]],
    numbers: dict[str, int],
    fresh: Iterator[int],
) -> tuple[dict[int, str], dict[str, list]]:
    """A pass's requests, each under the number it got in its first pass, and the new numbers."""
    new = {}
    for request_id in scheduled:
        if request_id not in numbers:
            numbers[request_id] = next(fresh)
            new[numbers[request_id]] = response_id(request_id)
    requests = {
        request_id: [numbers[request_id], tokens, *before[request_id], None]
        for request_id, tokens in scheduled.items()
    }
    return new, requests


class Recorder:
    def __init__(self, path: str, event: Callable) -> None:
        self.path, self.event = Path(path), event
        self.file = None
        self.passes, self.fresh = count(), count()
        self.numbers: dict[str, int] = {}
        self.flying: dict[int, dict] = {}
        self.launching = self.updating = self.tail = None

    def mark(self, label: str) -> None:
        """Ends the stretch `label` of the pass being launched, at this point of the GPU's queue."""
        if self.launching is None:
            return
        event = self.event()
        event.record()
        self.launching["marks"].append((label, self.tail, event))
        self.tail = event

    def clock(self, record: dict, step: str, call: Callable):
        started = time.perf_counter()
        result = call()
        spent = time.perf_counter() - started
        record["cpu"][step] = record["cpu"].get(step, 0.0) + spent
        return result

    def write(self, record: dict) -> None:
        marks = record.pop("marks")
        if marks:
            marks[-1][2].synchronize()
        for label, since, event in marks:
            if since is not None:
                spent = since.elapsed_time(event) / 1000
                record["gpu"][label] = record["gpu"].get(label, 0.0) + spent
        record["requests"] = list(record["requests"].values())
        if self.file is None:
            self.file = self.path.open("a", buffering=1)
        self.file.write(json.dumps(record) + "\n")


def patch(owner: type, name: str, around: Callable) -> None:
    """Makes owner.name run around(call, self, *args), where call() runs the original."""
    original = getattr(owner, name)

    @wraps(original)
    def patched(self, *args, **kwargs):
        return around(partial(original, self, *args, **kwargs), self, *args)

    setattr(owner, name, patched)


def hook(recorder: Recorder) -> None:
    from vllm.v1.core.sched.scheduler import Scheduler
    from vllm.v1.structured_output import StructuredOutputManager
    from vllm.v1.worker.gpu.async_utils import StepTimingCollector
    from vllm.v1.worker.gpu.model_runner import GPUModelRunner
    from vllm.v1.worker.gpu.sample.sampler import Sampler
    from vllm.v1.worker.gpu.structured_outputs import StructuredOutputsWorker

    def schedule(call, scheduler, *_):
        scheduled_at, started = time.time(), time.perf_counter()
        output = call()
        spent = time.perf_counter() - started
        cached = output.scheduled_cached_reqs
        before = {
            r.req_id: (r.num_computed_tokens, 0) for r in output.scheduled_new_reqs
        }
        before.update(
            zip(
                cached.req_ids,
                zip(cached.num_computed_tokens, cached.num_output_tokens, strict=True),
                strict=True,
            )
        )
        for request_id in output.finished_req_ids:
            recorder.numbers.pop(request_id, None)
        new, requests = rows(
            output.num_scheduled_tokens, before, recorder.numbers, recorder.fresh
        )
        recorder.flying[id(output)] = {
            "pass": next(recorder.passes),
            "time": scheduled_at,
            "cpu": {"schedule": spent},
            "gpu": {},
            "new": new,
            "requests": requests,
            "marks": [],
        }
        return output

    def execute_model(call, runner, output, *_):
        record = recorder.flying.get(id(output))
        if record is None:
            return call()
        if not output.total_num_scheduled_tokens:
            return recorder.clock(record, "launch", call)
        recorder.launching = record
        recorder.mark("between")
        result = recorder.clock(record, "launch", call)
        recorder.mark("forward")
        return result

    def forward_start(call, *_):
        recorder.mark("prepare")
        return call()

    def get_grammar_bitmask(call, scheduler, output):
        record = recorder.flying[id(output)]
        grammar = recorder.clock(record, "mask", call)
        if grammar is not None:
            for request_id in grammar.structured_output_request_ids:
                reply_format = scheduler.requests[request_id].structured_output_request
                record["requests"][request_id][-1] = (
                    reply_format.reasoning_ended is not False
                )
        return grammar

    def sample_tokens(call, *_):
        if recorder.launching is None:
            return call()
        recorder.mark("wait")
        result = recorder.clock(recorder.launching, "sample", call)
        recorder.launching = None
        return result

    def stretch(label: str) -> Callable:
        def around(call, *_):
            recorder.mark("logits")
            result = call()
            recorder.mark(label)
            return result

        return around

    def update_from_output(call, scheduler, output, *_):
        record = recorder.flying.pop(id(output), None)
        if record is None:
            return call()
        recorder.updating = record
        record["done"] = time.time()
        result = recorder.clock(record, "update", call)
        recorder.write(record)
        return result

    def accept_tokens(call, *_):
        return recorder.clock(recorder.updating, "accept", call)

    patch(Scheduler, "schedule", schedule)
    patch(Scheduler, "get_grammar_bitmask", get_grammar_bitmask)
    patch(Scheduler, "update_from_output", update_from_output)
    patch(StructuredOutputManager, "accept_tokens", accept_tokens)
    patch(GPUModelRunner, "execute_model", execute_model)
    patch(GPUModelRunner, "sample_tokens", sample_tokens)
    patch(StepTimingCollector, "forward_start", forward_start)
    patch(StructuredOutputsWorker, "apply_grammar_bitmask", stretch("mask"))
    patch(Sampler, "__call__", stretch("sample"))


def install() -> None:
    path = os.environ.get("THINKFAST_PASSES")
    if path:
        import torch

        hook(Recorder(path, partial(torch.cuda.Event, enable_timing=True)))
