# Know-how

Notes from making exam practice sheets with generators and AI agents.

## Generators

- **Keep the answer exact.** Use fractions or integers inside the generator and convert to a decimal only for printing. If the decimal does not end, choose other numbers.
- **Build from the answer.** Choose the answer first, then the numbers of the problem. Random numbers rarely give a pleasant answer.
- **Fail loudly.** A generator that cannot find numbers must stop with an error. A silent fallback puts a broken problem on paper.
- **Try several seeds.** A sheet that builds once proves only one seed. `check_seeds.py` runs the rest.
- **One source of truth.** Fix the generator, not the sheet. A fix made only in the `.tex` file disappears with the next build.

## Figures

- **The figure must agree with the text.** Compare them by machine: every segment and angle named in the problem has its letters on the figure, a right angle is drawn right, an obtuse one obtuse, and equal sides are about equal.
- **Two problems need two figures.** Repeated numbers or an identical drawing usually mean a copy that nobody changed.
- **Check the place, not only the drawing.** LaTeX can move a side figure to the next problem. Write labels with coordinates into the `.aux` file and compare them after the build.

## Checks

- **Every incident becomes a check.** Fix the error, then write a script that would have caught it.
- **Test the check.** Plant the defect and make sure that the script sees it. Then give it correct lines that look similar and make sure that it stays silent. The scripts here have a `--selftest` for that.
- **"No errors in the log" is not enough.** The sheet without Russian text had a clean log, a normal size and all its pages.

## AI agents

- **Read the rules before editing.** Agents invent their own solution format when they have not opened the instructions. A hook that blocks an edit until the right file has been read works better than a reminder.
- **Instructions get old.** Check by script that every path mentioned in them still exists.
- **Do not let agents roll back shared files.** Several sessions in one folder can destroy each other's work with one `git checkout`. See `git_guard.py` in [agent-housekeeping](https://github.com/dimaetoeto/agent-housekeeping).
