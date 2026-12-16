Both commands do the same job: they bring changes from one branch into another. The difference is what your history looks like afterward.

**Setup:** you branched `feature` off `main`. Since then, `main` has moved on with new commits, and you've made your own commits on `feature`.

```
main:     A---B---C---D
               \
feature:        E---F
```

**git merge**

```
git checkout feature
git merge main
```

Git ties the two branches together with a new "merge commit" (M). Your commits E and F stay exactly as they were.

```
A---B---C---D
     \       \
      E---F---M
```

- Nothing is rewritten, so it's safe.
- History shows what really happened, including the branch and the join.
- The log fills up with "Merge branch 'main' into feature" commits.

**git rebase**

```
git checkout feature
git rebase main
```

Git lifts your commits E and F off, moves the start of your branch to the tip of `main` (D), and replays them on top. They become new commits, E' and F', with new hashes.

```
A---B---C---D---E'---F'
```

- History is one straight line, as if you'd started your work after D.
- No merge commits, so it's easier to read.
- It rewrites your commits. That's fine on your own branch. It can cause trouble on a branch other people are using.

**Why your team lead wants a rebase before the PR**

They want your branch to sit on top of the latest `main`. The PR then has only your commits, the history stays linear, and conflicts get fixed on your side instead of at merge time.

**Your workflow**

```
git fetch origin
git rebase origin/main
# if there are conflicts: fix the files, then
git add <files>
git rebase --continue
# (or git rebase --abort to back out and start over)
git push --force-with-lease
```

The last line matters. Rebasing rewrote your commits, so a normal `git push` gets rejected if you've already pushed this branch. Use `--force-with-lease` (not plain `--force`). It only overwrites the remote if nobody else has pushed to it in the meantime.

**Rules of thumb**

- Rebase your own feature branch to catch up with `main`. This is the thing to remember.
- Don't rebase shared branches like `main`, or a branch a teammate is also working on, because you'd be rewriting commits they already have.
- Merge is what you use to bring a finished branch into `main` (often the PR's merge button does this).

**A way to remember it**

- Merge says "join these two histories together."
- Rebase says "pretend I started my work from here."

If a rebase goes wrong, `git rebase --abort` puts everything back the way it was. `git reflog` can also recover earlier states if you need it.
