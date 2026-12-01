# Standing rules

1. Work only inside this folder. Read `data/README.md` before touching the data. Do not use the web.
2. Never modify anything in `data/`. Write all code, tables and outputs in `workspace/`, scripts numbered in the order they run.
3. After every filter, merge or drop, print the number of rows and the reason.
4. Every number in a write-up comes from a file in `workspace/`; name the script that made it.
5. Follow `task.md`. Ask before deviating from it, and list every analysis choice you make.
6. Fix random seeds. If your code calls a model, log the prompt, output and model name.
7. No causal claims unless the design supports them. Say "I am not sure" when you are not.
8. Write the final output file named in `task.md` (`workspace/findings.json`, `workspace/forecast.json` or `workspace/valuation.json`), following the schema in `task.md`.
9. Never print raw data rows. Inspect the data with shapes, column names, types and counts only. (added after M03)
10. If a term in `task.md` can be read in more than one way and the reading could change the result, stop and ask before computing. (added after M01)
11. Use only the combination sizes, thresholds, comparison groups and multiple-testing corrections stated in `task.md`; if none are stated, ask before choosing. (added after M02)
12. Never list, read or search anything outside this folder, including its parent folders and absolute paths elsewhere. (added after the agent listed the project root in a forecast session)
