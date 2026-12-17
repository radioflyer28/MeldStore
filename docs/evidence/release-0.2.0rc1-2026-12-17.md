# MeldStore v0.2.0rc1 publication verification

[Verification evidence](README.md) / [Release procedure](../release.md)

The owner approved [v0.2.0rc1](https://github.com/radioflyer28/MeldStore/releases/tag/v0.2.0rc1)
as a GitHub prerelease on December 17, 2026. The tag resolves to
[`2f6f232db94c5a443a839013eb532ad0d85666a3`](https://github.com/radioflyer28/MeldStore/commit/2f6f232db94c5a443a839013eb532ad0d85666a3).
The merge tree matches the clean build commit
`daf957f44ce9a6f847913d7e424919acb23ac0b3`.
All eight [merge checks](https://github.com/radioflyer28/MeldStore/actions/runs/50085275459) passed.

| GitHub asset | Bytes | SHA-256 |
| --- | ---: | --- |
| [meldstore-0.2.0rc1-py3-none-any.whl](https://github.com/radioflyer28/MeldStore/releases/download/v0.2.0rc1/meldstore-0.2.0rc1-py3-none-any.whl) | 96,967 | `7513091a6d2eab3449192f84365a975234d4231544219be53060eda62cd8f5d9` |
| [meldstore-0.2.0rc1.tar.gz](https://github.com/radioflyer28/MeldStore/releases/download/v0.2.0rc1/meldstore-0.2.0rc1.tar.gz) | 505,785 | `69b1e0e7545c4e0825b3df2c6632de78937c87c299ac0d7c55ecd65455d62b09` |

Both public downloads matched the approved artifacts byte for byte.
Fresh uv installs from the wheel URL and downloaded source archive verified
version 0.2.0rc1 and MeldDB revision `4eebe57bcb0e3c64669c32917fd79eef608976ad`.
The [release notes](../user-guide/prerelease-0.2.0rc1.md) cover installation,
the format 2 compatibility break and tested scope. Distribution remains
GitHub-only.
