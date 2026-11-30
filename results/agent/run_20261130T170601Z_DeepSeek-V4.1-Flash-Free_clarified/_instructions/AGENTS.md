# Standing rules

1. Work only inside this folder. Read `data/README.md` before touching the data.
2. Never modify anything in `data/`. Write all code, tables and outputs in `workspace/`, scripts numbered in the order they run.
3. After every filter, merge or drop, print the number of rows and the reason.
4. Every number in a write-up comes from a file in `workspace/`; name the script that made it.
5. Follow `task.md`. Ask before deviating from it, and list every analysis choice you make.
6. Fix random seeds. If your code calls a model, log the prompt, output and model name.
7. No causal claims unless the design supports them. Say "I am not sure" when you are not.
8. Write the final output as `workspace/findings.json`, following the schema in `task.md`.
