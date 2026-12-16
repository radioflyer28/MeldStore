# MeldStore documentation

MeldStore stores immutable blobs with user-defined SQL metadata and explicit I/O.
Applications own their domain tables and relationships.

| Section | Use it to |
| --- | --- |
| [User Guide](user-guide/README.md) | Install MeldStore and store, find, retrieve and recover data. |
| [API Reference](api-reference/README.md) | Look up schemas, operations, transactions and storage guarantees. |
| [Contributor Guide](contributor-guide/README.md) | Develop, test and qualify changes using uv. |
| [Historical Plans](history/README.md) | Read original designs, evaluations and archived implementation work. |
| [Verification Evidence](evidence/README.md) | Inspect measured results, exact revisions and qualification limits. |

Start with the [installation and local-file walkthrough](../README.md#install-the-prerelease),
then the [generic application example](consumers.md).
For future work, see the [maintained follow-ups](implementation-plan.md#representative-postgresql-workloads-and-next-steps).

Existing topic URLs remain stable. Historical milestone labels and proposed APIs
do not replace current operation contracts. Qualification applies only to its
recorded deployment; RustFS results do not qualify AWS, and metadata-only
experiments do not qualify full-payload operations.
