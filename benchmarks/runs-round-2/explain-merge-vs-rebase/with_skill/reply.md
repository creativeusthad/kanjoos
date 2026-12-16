Both combine your branch with main. They differ in what history looks like afterward.

**Merge** ties the two histories together with a new "merge commit". Nothing is rewritten, so history shows exactly what happened, but it gets branchy.

**Rebase** takes your commits and replays them on top of the latest main, as if you had started your work today. History is a straight line, but your commits get new hashes (they are rewritten).

```
main:   A---B---C
             \
feature:      D---E

merge:   A---B---C-------M      (M = merge commit, D and E unchanged)
              \         /
               D-------E

rebase:  A---B---C---D'---E'    (D' and E' are copies of D and E)
```

What your lead wants, before opening a PR:

```
git fetch origin
git rebase origin/main
# fix conflicts if any, then: git add . && git rebase --continue
git push --force-with-lease
```

The force push is needed because rebase rewrote your commits. Only rebase branches that are yours alone. Never rebase shared ones like main.

Rule of thumb: rebase to update your own branch, merge to land it.
