Both commands do the same job: they bring changes from one branch into another. The difference is what history looks like afterwards.

Say `main` has moved on since you branched off:

```
A---B---C          main
     \
      D---E        feature
```

**Merge** ties the two branches together with a new "merge commit":

```
A---B---C-------M  main
     \         /
      D-------E    feature
```

- Your commits D and E stay exactly as they were.
- History shows what really happened: two lines of work that were joined.
- The cost is extra merge commits, so the log can get tangled.

**Rebase** replays your commits on top of the latest `main`:

```
A---B---C---D'---E'   feature (rebased)
```

- D and E are rewritten as new commits (D' and E') with new hashes.
- History is one straight line, as if you had started your work after C.
- The cost is that you are rewriting history.

A way to remember it: merge adds a commit that joins the branches, and rebase moves your branch to start from a newer point.

**Why your team lead wants you to rebase before a PR**

When you rebase your feature branch onto the latest `main`, the PR contains only your commits on top of current code. Conflicts get resolved on your side, before review, and the final history stays clean and linear. Reviewers then see just your changes.

The usual workflow:

```
git fetch origin
git switch my-feature
git rebase origin/main
# fix any conflicts, then: git add <files> && git rebase --continue
git push --force-with-lease
```

The force push is needed because rebase rewrote your commits. Use `--force-with-lease`, not plain `--force`. It refuses to overwrite commits on the remote that you haven't seen.

**The one rule**

Don't rebase commits that other people have already pulled and built on, such as `main` or a shared branch. Rewriting shared history breaks their copies. Rebasing your own feature branch is fine. Merging is the safer choice for shared branches.

**Quick bail-out:** if a rebase goes wrong, run `git rebase --abort` and you're back where you started. `git reflog` can recover almost anything else.

Rebase your own branch to keep it current and tidy, and merge when you're combining finished work into a shared branch (and check whether your team squash-merges PRs, since that changes how the final history looks).
