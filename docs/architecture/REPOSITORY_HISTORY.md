# Repository history architecture

Select an imported repository, then explicitly upload a self-contained Git bundle. For the desired local branch, run the following command in the chosen source repository.

    git bundle create actovyn-history.bundle HEAD

ACTOVYN reads up to 20 recent commits from a bundle up to 10 MiB in a disposable bare repository. It caches real identities, parent IDs, authors, timestamps, messages, file counts and bounded text patches under the selected ACTOVYN repository. Patch parsing excludes sensitive paths and content. Merge comparisons use the first parent. SHA-1 bundles are supported. The source repository and working tree remain unaffected.

The separate public GitHub detail panel supports explicit unauthenticated issue and pull request refresh for configured public origins. Cached reads work offline. It records available comments, reviews, file summaries and patch snippets under scoped repository, kind and number keys. Results are paginated and bounded. Rate limits or unavailable remote patches can leave partial data. No credentials or publication capabilities are involved.
