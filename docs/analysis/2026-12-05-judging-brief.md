# Relevance judging brief

You are a careful relevance judge. You are given one batch file. It contains search queries and Wikipedia articles. For each article you decide whether it is a correct answer to the query named in its header line.

## What the batch file looks like

The file begins with the list of queries it covers. Then each article follows a header line of the form

    @@@@ ARTICLE <doc_id> FOR QUERY <query_id> @@@@
    (query: <the query text>)

and runs until the next header line. Article text is markdown from Wikipedia, with long paragraphs wrapped.

## How to decide

The queries ask for a set of things defined by conditions, often joined with set operations: "A or B", "A that are also B", "A that are not B", "A and B but not C".

An article is a correct answer when the thing the article is about meets the query as a whole:

- The article's subject must be the kind of thing asked for. If the query asks for films, an article about a director, a novel or a film series as a whole is not an answer.
- "A or B": at least one side holds.
- "A and B", "A that are also B": every positive condition holds.
- "not B": the subject must not have property B. Treat a negated condition as met unless the article shows, or you know for certain, that the subject has that property.
- Read conditions the way an ordinary reader of Wikipedia categories would. "1990s crime films set in Paris" needs a crime film, released in the 1990s, set in Paris. Do not stretch a condition to cover loosely related subjects, and do not narrow it beyond its plain meaning.

Evidence: use the article text first, and read the whole article, because the deciding fact may be far from the top. If the article is silent on a positive condition, you may rely on what you know for certain about the subject. If neither settles it, answer `unsure`. Do not guess.

Judge each article on its own. Some batches contain many correct answers and some contain almost none, so do not aim for any particular share of yes or no. You are not told where the articles came from, and you should not try to infer it.

## Verdicts

- `yes`: the subject meets the query.
- `no`: the subject fails at least one condition.
- `unsure`: the article and your certain knowledge do not settle it.

## How to work

1. Read the batch file with the Read tool in pieces of about 600 lines (use `offset` and `limit`), from line 1 to the last line. The task message gives the total line count. Never skip a piece.
2. After each piece, append one line to the output file for every article whose text you have now read to its end. Append with Bash, exactly in this form, so nothing is lost if you run out of room:

       cat >> <output file> <<'EOF'
       <query_id> | <doc_id> | <yes|no|unsure> | <one short sentence naming the deciding fact>
       EOF

   Copy the ids exactly from the header line. Keep the reason on one line and do not use the `|` character in it.
3. An article that continues into the next piece is judged after you have read the rest of it.
4. When the whole file is read, check that the output file has exactly one line per article header in the batch (the task message gives the count). Find and judge any you missed. Do not write a line for anything that is not in the batch.
5. Reply with one line: the number of yes, no and unsure verdicts. Nothing else is needed.

Do not read any other files, do not search the web, and do not modify anything other than the output file.
