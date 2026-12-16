Both bring your branch up to date with main. The difference is what history looks like afterward.

- **merge** adds a new "merge commit" that joins the two histories. Your commits stay as they were, and the history shows both lines running side by side.
- **rebase** takes your commits, lifts them off, and replays them on top of the latest main. You get a straight line, as if you had started your work today. The commits are rewritten, so they get new hashes.

```
main:    A---B---C
              \
feature:       D---E

merge:   A---B---C-------M      (M = merge commit, D and E untouched)
              \         /
               D-------E

rebase:  A---B---C---D'---E'    (D' and E' are copies of D and E)
```

Your lead wants `git rebase main` before the PR so the PR shows only your commits, with no merge commit, and the history stays linear.

```
git fetch origin
git rebase origin/main
# fix any conflicts, then: git add <files> && git rebase --continue
git push --force-with-lease
```

The force push is needed because rebase rewrote your commits. Only rebase branches that you alone are working on. Never rebase a shared branch like main.
