# Architecture graph

Nodes are stored repository files. Edges are resolved Python import declarations with a source path, target path, one-based line and declaration text. The analyzer indexes qualified module names, recognizes `src` layouts and resolves package-relative imports. Ambiguous, dynamic and external imports are left unresolved. The UI renders selectable directed relationships and can filter by source or target. Cyclic groups come from strongly connected components of resolved edges. The source viewer highlights an actual declaration from the same immutable snapshot.

This view models static module imports. Runtime service calls, dependency injection, call graphs and JavaScript/TypeScript dependencies remain outside current extraction coverage.
