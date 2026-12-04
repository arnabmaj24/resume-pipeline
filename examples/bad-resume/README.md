# A resume built to fail

`resume.tex` breaks the rules on purpose (fictional "Sam Example"), so you can see what each checker stage catches.
It doesn't use the repo's preamble.

```
cd examples/bad-resume
latexmk -pdf -outdir=build resume.tex
python3 ../../tools/resumecheck build/resume.pdf --keywords keywords.txt --tex resume.tex
```

What's wrong with it, and the stage that reports each:

| Problem | Stage |
|---|---|
| "LinkedIn" and "GitHub" as link labels: an ATS keeps the label and drops the URL | parse, source |
| No email address | parse (FAIL) |
| "Where I've Worked" instead of "Experience"; no Projects section | parse |
| "Sept", a bare-year range "2022 - 2023", a bare-year graduation | parse |
| Two-column Skills block: extracted text interleaves the columns | extract (FAIL) |
| "45% faster": the unescaped `%` deletes the rest of the line in the PDF | source (FAIL) |
| "Responsible for", "helped", "worked on", "I", an "-ing" opener, bullets without numbers | content |
| A file name without the candidate's name | format |
| Missing required keywords (Zephyr, MPC) | keywords (FAIL) |
