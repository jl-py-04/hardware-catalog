# Third-party notices

The original project code is licensed under MIT; see [LICENSE](LICENSE).
Third-party components retain their own copyright notices and licenses.

This overview lists direct dependencies and selected supporting packages in the
development environment. It is not a complete inventory of transitive packages,
generated frontend assets or libraries bundled inside binary wheels. Preserve
the applicable license files and notices when redistributing those components.

## Python packages

| Package | Version | License | Upstream project |
| --- | --- | --- | --- |
| fastapi | 0.170.9 | MIT | [FastAPI](https://github.com/fastapi/fastapi) |
| uvicorn | 0.58.0 | BSD-3-Clause | [Uvicorn](https://github.com/Kludex/uvicorn) |
| pydantic | 2.14.4 | MIT | [Pydantic](https://github.com/pydantic/pydantic) |
| starlette | 1.11.2 | BSD-3-Clause | [Starlette](https://github.com/Kludex/starlette) |
| psycopg | 3.3.11 | LGPL-3.0-only | [Psycopg](https://github.com/psycopg/psycopg) |
| psycopg-binary | 3.3.11 | LGPL-3.0-only; see binary libraries below | [Psycopg](https://github.com/psycopg/psycopg) |
| PyJWT | 2.15.1 | MIT | [PyJWT](https://github.com/jpadilla/pyjwt) |
| pwdlib | 0.4.2 | MIT | [pwdlib](https://github.com/frankie567/pwdlib) |
| argon2-cffi | 25.1.0 | MIT | [argon2-cffi](https://github.com/hynek/argon2-cffi) |
| httpx | 0.29.0 | BSD-3-Clause | [HTTPX](https://github.com/encode/httpx) |
| python-dotenv | 1.2.5 | BSD-3-Clause | [python-dotenv](https://github.com/theskumar/python-dotenv) |
| python-multipart | 0.0.37 | Apache-2.0 | [python-multipart](https://github.com/Kludex/python-multipart) |
| reflex | 0.12.1.post1 | Apache-2.0 | [Reflex](https://github.com/reflex-dev/reflex) |
| pytest | 9.2.0 | MIT | [pytest](https://github.com/pytest-dev/pytest) |

Versions and license identifiers were checked against the installed distribution
metadata on November 29, 2026; Reflex 0.11.0 was rechecked on November 30, 2026.
FastAPI 0.165.2 and Pydantic 2.14.4 were checked against their distribution
metadata in an isolated test environment on December 6, 2026.
Starlette 1.11.2, python-multipart 0.0.37, python-dotenv 1.2.5, FastAPI
0.170.9, Reflex 0.12.1.post1 and Uvicorn 0.58.0 were checked against their
wheel metadata on January 1, 2027.
HTTPX 0.29.0, Psycopg 3.3.11, psycopg-binary 3.3.11 and pwdlib 0.4.2 were
checked against their wheels on January 1, 2027. The pwdlib wheel includes
the MIT license in its distribution metadata directory.
Argon2 support is selected through the `pwdlib[argon2]` extra.

## Psycopg and binary libraries

Psycopg 3.3.11 uses
[LGPL-3.0-only](https://github.com/psycopg/psycopg/blob/3.3.11/LICENSE.txt).
Its license and redistribution requirements remain applicable when the library
is distributed with this project.

The `psycopg[binary]` extra installs a self-contained binary package with native
client libraries. Their licenses must also be retained and reviewed for the
particular wheel being distributed. The Python package's LGPL identifier does
not replace the licenses of its bundled libraries. Relevant upstream references
include the [PostgreSQL license](https://www.postgresql.org/about/licence/) for
libpq and the [OpenSSL licensing information](https://openssl-library.org/source/license/).

## Services and frontend builds

PostgreSQL is a separate database service. Groq is an optional external API;
its service and model terms are separate from this project's MIT license.

Reflex generates a frontend with additional JavaScript dependencies. A packaged
frontend distribution must preserve the applicable notices for its actual build;
the Python package table above does not inventory that generated build.