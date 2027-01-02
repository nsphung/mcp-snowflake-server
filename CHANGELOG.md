# Changelog

## [0.18.1](https://github.com/nsphung/mcp-snowflake-server/compare/v0.18.0...v0.18.1) (2027-01-02)


### 🧹 Miscellaneous

* **deps-dev:** bump types-pyyaml from 6.0.12.20261206 to 6.0.12.20261226 ([#206](https://github.com/nsphung/mcp-snowflake-server/issues/206)) ([e3030e7](https://github.com/nsphung/mcp-snowflake-server/commit/e3030e78b1bd3df631aa46093ec89eab64e19b09))
* **deps:** bump the actions-minor group across 1 directory with 2 updates ([#213](https://github.com/nsphung/mcp-snowflake-server/issues/213)) ([d758af2](https://github.com/nsphung/mcp-snowflake-server/commit/d758af21aa76b564a7bc8827b2e857832a09e847))
* **deps:** bump the actions-patch group across 1 directory with 4 updates ([#211](https://github.com/nsphung/mcp-snowflake-server/issues/211)) ([5ccb3da](https://github.com/nsphung/mcp-snowflake-server/commit/5ccb3daca6dac8a29f84d32c659db1811fb13033))
* **deps:** bump the patch-updates group across 1 directory with 3 updates ([#210](https://github.com/nsphung/mcp-snowflake-server/issues/210)) ([87aa0ab](https://github.com/nsphung/mcp-snowflake-server/commit/87aa0ab8c192a80005620f40962ca3c8795a7f43))

## [0.18.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.17.0...v0.18.0) (2026-12-17)


### ✨ Features

* include PID and ISO 8601 offset in log format (closes [#140](https://github.com/nsphung/mcp-snowflake-server/issues/140)) ([#202](https://github.com/nsphung/mcp-snowflake-server/issues/202)) ([3c5869c](https://github.com/nsphung/mcp-snowflake-server/commit/3c5869ce541d8b1e4bad526bd0b6499e97fc27b8))


### 🐛 Bug Fixes

* Update sqlglot to 30.40.0 and improve error recursion in SQLWriteDetector ([#200](https://github.com/nsphung/mcp-snowflake-server/issues/200)) ([5915b77](https://github.com/nsphung/mcp-snowflake-server/commit/5915b77fa46c738fd0588cd3d38d351786139461))

## [0.17.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.16.1...v0.17.0) (2026-12-17)


### ✨ Features

* extend read function coverage for Snowflake queries ([#197](https://github.com/nsphung/mcp-snowflake-server/issues/197)) ([9824237](https://github.com/nsphung/mcp-snowflake-server/commit/9824237f9ec49587e8fe739a8d34ef12dc39b1c3))


### 🐛 Bug Fixes

* **db:** Handle lost sessions and bound reconnect cleanup ([#196](https://github.com/nsphung/mcp-snowflake-server/issues/196)) ([99a6989](https://github.com/nsphung/mcp-snowflake-server/commit/99a6989e07614fae6d5a31f2f15a9859ceeaec5c))
* Enhance read_query rejection msg for better clarity and coverage ([#198](https://github.com/nsphung/mcp-snowflake-server/issues/198)) ([9511163](https://github.com/nsphung/mcp-snowflake-server/commit/9511163a4de6c7a71f81115a8e9da522f0412548))


### 🧹 Miscellaneous

* **deps-dev:** bump prek from 0.5.12 to 0.6.0 in the minor-updates group across 1 directory ([#184](https://github.com/nsphung/mcp-snowflake-server/issues/184)) ([e72b34a](https://github.com/nsphung/mcp-snowflake-server/commit/e72b34af9e73838a45306f6b31205f055bf94022))
* **deps-dev:** bump prek from 0.6.0 to 0.6.1 in the patch-updates group ([#188](https://github.com/nsphung/mcp-snowflake-server/issues/188)) ([3d41e37](https://github.com/nsphung/mcp-snowflake-server/commit/3d41e37176bdd69496217d90d0cbab45f3a0a2bb))
* **deps-dev:** bump ruff from 0.17.6 to 0.17.7 in the patch-updates group ([#194](https://github.com/nsphung/mcp-snowflake-server/issues/194)) ([d45525e](https://github.com/nsphung/mcp-snowflake-server/commit/d45525e52b4e9f3cc506344c379b9f8a2959bb61))
* **deps-dev:** bump types-pyyaml from 6.0.12.20261122 to 6.0.12.20261206 ([#189](https://github.com/nsphung/mcp-snowflake-server/issues/189)) ([bb3820d](https://github.com/nsphung/mcp-snowflake-server/commit/bb3820d67c986d2cfa8f46ede9212bd855969845))
* **deps:** bump docker/github-builder/.github/workflows/build.yml from 1.20.0 to 1.21.0 in the actions-minor group across 1 directory ([#186](https://github.com/nsphung/mcp-snowflake-server/issues/186)) ([7bb842e](https://github.com/nsphung/mcp-snowflake-server/commit/7bb842e0776955bd0399656f97078c95f8cd6d26))
* **deps:** bump the actions-patch group with 2 updates ([#185](https://github.com/nsphung/mcp-snowflake-server/issues/185)) ([9e3a7a0](https://github.com/nsphung/mcp-snowflake-server/commit/9e3a7a0ffd1a68e4b4ed5a80b66f8d20f51d72d4))
* **deps:** bump the actions-patch group with 2 updates ([#195](https://github.com/nsphung/mcp-snowflake-server/issues/195)) ([c7ceba6](https://github.com/nsphung/mcp-snowflake-server/commit/c7ceba6a4876379d55704d37d82dc13419e3a9f7))

## [0.16.1](https://github.com/nsphung/mcp-snowflake-server/compare/v0.16.0...v0.16.1) (2026-12-08)


### 🐛 Bug Fixes

* serialize Snowflake values and recognize safe SQL functions ([#183](https://github.com/nsphung/mcp-snowflake-server/issues/183)) ([a763c7c](https://github.com/nsphung/mcp-snowflake-server/commit/a763c7cedcc84ebf68d97da7f7b59aef78126f18))


### 🧹 Miscellaneous

* **deps:** bump filelock from 4.2.4 to 4.3.0 ([#181](https://github.com/nsphung/mcp-snowflake-server/issues/181)) ([238ed34](https://github.com/nsphung/mcp-snowflake-server/commit/238ed34c288af58a245ae238001e8dc855c66c3b))

## [0.16.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.15.1...v0.16.0) (2026-12-04)


### ✨ Features

* Replace sqlparse with sqlglot for SQL parsing and validation ([#179](https://github.com/nsphung/mcp-snowflake-server/issues/179)) ([6b9025b](https://github.com/nsphung/mcp-snowflake-server/commit/6b9025b945473b960a959b666bea8116eed0a310))

## [0.15.1](https://github.com/nsphung/mcp-snowflake-server/compare/v0.15.0...v0.15.1) (2026-12-04)


### 🐛 Bug Fixes

* **db:** handle expired Snowflake sessions safely (fix [#139](https://github.com/nsphung/mcp-snowflake-server/issues/139)) ([#178](https://github.com/nsphung/mcp-snowflake-server/issues/178)) ([a4d7dda](https://github.com/nsphung/mcp-snowflake-server/commit/a4d7ddabf52cce284f7be48b56ddae69158236bf))

## [0.15.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.14.8...v0.15.0) (2026-12-03)


### ✨ Features

* add max-rows and max-result-bytes options for query limits ([#174](https://github.com/nsphung/mcp-snowflake-server/issues/174)) ([44cec1a](https://github.com/nsphung/mcp-snowflake-server/commit/44cec1a038930871211cd201ed697764f36edee0))


### 🧹 Miscellaneous

* **deps:** bump astral-sh/setup-uv from 10.3.3 to 10.4.0 ([#171](https://github.com/nsphung/mcp-snowflake-server/issues/171)) ([ff220e2](https://github.com/nsphung/mcp-snowflake-server/commit/ff220e2631721a6e989676e73cdeb156bcc4fb0f))
* **deps:** bump docker/github-builder/.github/workflows/build.yml from 1.19.0 to 1.20.0 ([#170](https://github.com/nsphung/mcp-snowflake-server/issues/170)) ([c9bbf35](https://github.com/nsphung/mcp-snowflake-server/commit/c9bbf35c0487b347858d55ae195b30ab72865804))
* **deps:** bump the actions-patch group across 1 directory with 2 updates ([#176](https://github.com/nsphung/mcp-snowflake-server/issues/176)) ([d4d5032](https://github.com/nsphung/mcp-snowflake-server/commit/d4d5032e22230d8cfadd33e87e86bbf5da4bebb7))


### ⚙️ CI/CD & Ops

* group GitHub Actions dependabot updates and add cooldown ([#175](https://github.com/nsphung/mcp-snowflake-server/issues/175)) ([ababacd](https://github.com/nsphung/mcp-snowflake-server/commit/ababacd3e12d6cfda51783ce68c3874bf72297f3))

## [0.14.8](https://github.com/nsphung/mcp-snowflake-server/compare/v0.14.7...v0.14.8) (2026-12-02)


### 🐛 Bug Fixes

* harden SQL read-query validation (GHSA-5366-x7vr-p2cw) ([b3358fb](https://github.com/nsphung/mcp-snowflake-server/commit/b3358fb1b835bf4f32b4470925e2fcdde6422b94))


### ✅ Tests

* Add more test coverage ([#168](https://github.com/nsphung/mcp-snowflake-server/issues/168)) ([17f0529](https://github.com/nsphung/mcp-snowflake-server/commit/17f052946271fdf4b50d2c5412f8a14d5d7deea0))

## [0.14.7](https://github.com/nsphung/mcp-snowflake-server/compare/v0.14.6...v0.14.7) (2026-12-01)


### 🐛 Bug Fixes

* block DCL and USE statements in read_query (GHSA-vr4q-qmpf-6m9g) ([2405446](https://github.com/nsphung/mcp-snowflake-server/commit/240544631d6e2df7feb03ed2596a0078dc9a58fd))


### 🧹 Miscellaneous

* **deps-dev:** bump types-pyyaml from 6.0.12.20260815 to 6.0.12.20261122 ([#166](https://github.com/nsphung/mcp-snowflake-server/issues/166)) ([827dd99](https://github.com/nsphung/mcp-snowflake-server/commit/827dd99358b162f309827172b29e3b461e1952bd))
* **deps:** bump jsonschema from 4.25.1 to 4.26.0 in the minor-updates group across 1 directory ([#165](https://github.com/nsphung/mcp-snowflake-server/issues/165)) ([af04f71](https://github.com/nsphung/mcp-snowflake-server/commit/af04f71a794cdd131532277c43ac97b053aa7dfe))
* **deps:** bump the patch-updates group across 1 directory with 4 updates ([#164](https://github.com/nsphung/mcp-snowflake-server/issues/164)) ([eb4f59f](https://github.com/nsphung/mcp-snowflake-server/commit/eb4f59f10ca9220d2b956081381db0bc82238d9e))

## [0.14.6](https://github.com/nsphung/mcp-snowflake-server/compare/v0.14.5...v0.14.6) (2026-12-01)


### 🧹 Miscellaneous

* **deps-dev:** bump the minor-updates group across 1 directory with 5 updates ([#160](https://github.com/nsphung/mcp-snowflake-server/issues/160)) ([abef094](https://github.com/nsphung/mcp-snowflake-server/commit/abef0948d881e61e60015ce83b3c88fd496a06f1))
* **deps:** bump amannn/action-semantic-pull-request from 6.1.1 to 6.1.2 ([#158](https://github.com/nsphung/mcp-snowflake-server/issues/158)) ([8094aff](https://github.com/nsphung/mcp-snowflake-server/commit/8094aff25f144d438a3b00709ebfd0530f7e8f4c))
* **deps:** bump amannn/action-semantic-pull-request from 6.1.2 to 6.1.3 ([#161](https://github.com/nsphung/mcp-snowflake-server/issues/161)) ([1e0c0ed](https://github.com/nsphung/mcp-snowflake-server/commit/1e0c0edf473a2de77ee013b5b9339d7bc0621d1c))
* **deps:** bump astral-sh/setup-uv from 10.3.0 to 10.3.3 ([#157](https://github.com/nsphung/mcp-snowflake-server/issues/157)) ([56e1ef8](https://github.com/nsphung/mcp-snowflake-server/commit/56e1ef8b7c6332e19f75c7bd326df62154d02c8e))
* **deps:** bump docker/github-builder/.github/workflows/build.yml from 1.17.0 to 1.19.0 ([#156](https://github.com/nsphung/mcp-snowflake-server/issues/156)) ([d4f294e](https://github.com/nsphung/mcp-snowflake-server/commit/d4f294ea039f12c487d58c05816781b825d87a6f))
* **deps:** bump j178/prek-action from 3.1.0 to 3.1.1 ([#163](https://github.com/nsphung/mcp-snowflake-server/issues/163)) ([9cf70ec](https://github.com/nsphung/mcp-snowflake-server/commit/9cf70ecef8c016413ef4e765259bbdd9d4d94164))
* **deps:** bump mcp from 1.30.0 to 2.3.0 ([#121](https://github.com/nsphung/mcp-snowflake-server/issues/121)) ([47913c3](https://github.com/nsphung/mcp-snowflake-server/commit/47913c3bdcc09ee25becaf9fcea98523b50f75b7))
* **deps:** bump ossf/scorecard-action from 2.5.0 to 2.6.0 ([#162](https://github.com/nsphung/mcp-snowflake-server/issues/162)) ([5c69b5d](https://github.com/nsphung/mcp-snowflake-server/commit/5c69b5da6ef07b9e80751c19a9852bc15d6860b8))

## [0.14.5](https://github.com/nsphung/mcp-snowflake-server/compare/v0.14.4...v0.14.5) (2026-11-11)


### 🧹 Miscellaneous

* **deps:** bump actions/download-artifact from 8.0.1 to 8.0.2 ([#144](https://github.com/nsphung/mcp-snowflake-server/issues/144)) ([d70010f](https://github.com/nsphung/mcp-snowflake-server/commit/d70010fb2f71be95bbccb52e066eb2fb0f2be776))
* **deps:** bump actions/upload-artifact from 7.0.1 to 7.0.2 ([#147](https://github.com/nsphung/mcp-snowflake-server/issues/147)) ([31d2db2](https://github.com/nsphung/mcp-snowflake-server/commit/31d2db223248159ccdf44ef2da07314f8e506147))
* **deps:** bump astral-sh/setup-uv from 10.1.0 to 10.2.0 ([#136](https://github.com/nsphung/mcp-snowflake-server/issues/136)) ([e036b22](https://github.com/nsphung/mcp-snowflake-server/commit/e036b22666f2c600de08fdb7f73cd8954d053da3))
* **deps:** bump astral-sh/setup-uv from 10.2.0 to 10.3.0 ([#145](https://github.com/nsphung/mcp-snowflake-server/issues/145)) ([72f4b25](https://github.com/nsphung/mcp-snowflake-server/commit/72f4b252e447a0b2a9455275d1a2bfb7a7dd2612))
* **deps:** bump codecov/codecov-action from 7.0.0 to 7.1.1 ([#131](https://github.com/nsphung/mcp-snowflake-server/issues/131)) ([580e201](https://github.com/nsphung/mcp-snowflake-server/commit/580e20136f2a0981fed119eed9206dd59cdaf5bf))
* **deps:** bump docker/build-push-action from 7.3.0 to 7.4.0 ([#135](https://github.com/nsphung/mcp-snowflake-server/issues/135)) ([1d94393](https://github.com/nsphung/mcp-snowflake-server/commit/1d943931143345ef014ce23f54b4d66b92035f77))
* **deps:** bump docker/login-action from 4.6.0 to 4.7.0 ([#151](https://github.com/nsphung/mcp-snowflake-server/issues/151)) ([6d0c02f](https://github.com/nsphung/mcp-snowflake-server/commit/6d0c02fdb45249a7db1a2f684552497e392689c9))
* **deps:** bump docker/setup-buildx-action from 4.3.0 to 4.4.1 ([#130](https://github.com/nsphung/mcp-snowflake-server/issues/130)) ([eba1fa9](https://github.com/nsphung/mcp-snowflake-server/commit/eba1fa93d157adff63f7d2f7b91bc21e46a9dfa2))
* **deps:** bump github/codeql-action/upload-sarif from 4.38.0 to 4.38.1 ([#129](https://github.com/nsphung/mcp-snowflake-server/issues/129)) ([d2971d3](https://github.com/nsphung/mcp-snowflake-server/commit/d2971d3fa6dc6b7e8ba0231369b345fdb3c11a02))
* **deps:** bump github/codeql-action/upload-sarif from 4.38.1 to 4.38.2 ([#134](https://github.com/nsphung/mcp-snowflake-server/issues/134)) ([10fccad](https://github.com/nsphung/mcp-snowflake-server/commit/10fccad5fa915f3e1263492a19f24bb8c8c79f5e))
* **deps:** bump github/codeql-action/upload-sarif from 4.38.2 to 4.39.1 ([#150](https://github.com/nsphung/mcp-snowflake-server/issues/150)) ([4c38cb1](https://github.com/nsphung/mcp-snowflake-server/commit/4c38cb1d0c86fe084ffc363069447ae3c18e465f))
* **deps:** bump j178/prek-action from 3.0.0 to 3.1.0 ([#155](https://github.com/nsphung/mcp-snowflake-server/issues/155)) ([910d2e3](https://github.com/nsphung/mcp-snowflake-server/commit/910d2e307987a085e75e865b48dfbd6d84cba17e))
* **deps:** bump ossf/scorecard-action from 2.4.4 to 2.5.0 ([#143](https://github.com/nsphung/mcp-snowflake-server/issues/143)) ([d8ba5f6](https://github.com/nsphung/mcp-snowflake-server/commit/d8ba5f6c8733b915a8e6eceae5e5283b418fe84d))
* **deps:** bump pypa/gh-action-pypi-publish from 1.14.2 to 1.14.3 ([#149](https://github.com/nsphung/mcp-snowflake-server/issues/149)) ([d2ea5a1](https://github.com/nsphung/mcp-snowflake-server/commit/d2ea5a1d9fc49200d2a469771792d67a7cd5bc4b))
* **deps:** Upgrade MCP and Snowflake connector ([#146](https://github.com/nsphung/mcp-snowflake-server/issues/146)) ([7472c70](https://github.com/nsphung/mcp-snowflake-server/commit/7472c70a90bc0244cb6172147566b6633a4a70d2))

## [0.14.4](https://github.com/nsphung/mcp-snowflake-server/compare/v0.14.3...v0.14.4) (2026-09-24)


### 🐛 Bug Fixes

* Better read-only detection fix [#128](https://github.com/nsphung/mcp-snowflake-server/issues/128) ([#132](https://github.com/nsphung/mcp-snowflake-server/issues/132)) ([94bd041](https://github.com/nsphung/mcp-snowflake-server/commit/94bd0414b45279fc599ef7e98268b3706566f62a))


### 🧹 Miscellaneous

* **deps-dev:** bump types-pyyaml from 6.0.12.20260724 to 6.0.12.20260815 ([#120](https://github.com/nsphung/mcp-snowflake-server/issues/120)) ([e5596c5](https://github.com/nsphung/mcp-snowflake-server/commit/e5596c575072a4c0c41b6b445589e221677f8032))
* **deps:** bump astral-sh/setup-uv from 8.2.0 to 10.1.0 ([#126](https://github.com/nsphung/mcp-snowflake-server/issues/126)) ([bbc86ab](https://github.com/nsphung/mcp-snowflake-server/commit/bbc86ab2c3e88dec2715002539b079582e3dfe9b))
* **deps:** bump docker/github-builder/.github/workflows/build.yml from 1.14.0 to 1.17.0 ([#124](https://github.com/nsphung/mcp-snowflake-server/issues/124)) ([ab68ced](https://github.com/nsphung/mcp-snowflake-server/commit/ab68cedfeec0201e3bf2ff8ca811ef89f9983322))
* **deps:** bump docker/setup-buildx-action from 4.2.0 to 4.3.0 ([#125](https://github.com/nsphung/mcp-snowflake-server/issues/125)) ([a977ff5](https://github.com/nsphung/mcp-snowflake-server/commit/a977ff55a4686d8512a1b96a832fa72b438dc07f))
* **deps:** bump github/codeql-action/upload-sarif from 4.37.3 to 4.37.9 ([#123](https://github.com/nsphung/mcp-snowflake-server/issues/123)) ([ffddce3](https://github.com/nsphung/mcp-snowflake-server/commit/ffddce351b7aa8e3c48e7db309d5f0c81405ee0e))
* **deps:** bump github/codeql-action/upload-sarif from 4.37.9 to 4.38.0 ([#127](https://github.com/nsphung/mcp-snowflake-server/issues/127)) ([4e58cc5](https://github.com/nsphung/mcp-snowflake-server/commit/4e58cc53d8ed622572ef78dacfbda1fd2b6f4f63))

## [0.14.3](https://github.com/nsphung/mcp-snowflake-server/compare/v0.14.2...v0.14.3) (2026-09-04)


### 🐛 Bug Fixes

* **ci:** bump pypa/gh-action-pypi-publish to v1.14.2 for metadata v2.5 support ([#117](https://github.com/nsphung/mcp-snowflake-server/issues/117)) ([3eb84d3](https://github.com/nsphung/mcp-snowflake-server/commit/3eb84d36ced90c38f69caa15634733f29b3947d4))

## [0.14.2](https://github.com/nsphung/mcp-snowflake-server/compare/v0.14.1...v0.14.2) (2026-09-04)


### 🐛 Bug Fixes

* **deps:** update security dependency constraints ([#116](https://github.com/nsphung/mcp-snowflake-server/issues/116)) ([dc965e3](https://github.com/nsphung/mcp-snowflake-server/commit/dc965e3950cb24c6be15fc3971db0b40911ca6b3))


### 🧹 Miscellaneous

* **deps-dev:** bump the patch-updates group with 2 updates ([#106](https://github.com/nsphung/mcp-snowflake-server/issues/106)) ([6835980](https://github.com/nsphung/mcp-snowflake-server/commit/6835980dc56e03f5004a7293649e6ef9dd7e8f57))
* **deps-dev:** bump types-pyyaml from 6.0.12.20260518 to 6.0.12.20260724 ([#112](https://github.com/nsphung/mcp-snowflake-server/issues/112)) ([873a959](https://github.com/nsphung/mcp-snowflake-server/commit/873a95944b238e143eb4ec765f8610e4e1f71751))
* **deps:** bump docker/login-action from 4.4.0 to 4.6.0 ([#110](https://github.com/nsphung/mcp-snowflake-server/issues/110)) ([3c74d4f](https://github.com/nsphung/mcp-snowflake-server/commit/3c74d4f61331de339489dcc4bf9ab1bc75e09396))
* **deps:** bump j178/prek-action from 2.0.5 to 3.0.0 ([#109](https://github.com/nsphung/mcp-snowflake-server/issues/109)) ([f48a798](https://github.com/nsphung/mcp-snowflake-server/commit/f48a7989baf22f1f51eb34ad7b8d6dc37e761776))
* **deps:** bump ossf/scorecard-action from 2.4.3 to 2.4.4 ([#108](https://github.com/nsphung/mcp-snowflake-server/issues/108)) ([cdf5ee8](https://github.com/nsphung/mcp-snowflake-server/commit/cdf5ee8b3eb38d2e46a39a39f71e5d47ceb1065c))
* **deps:** bump the patch-updates group across 1 directory with 4 updates ([#115](https://github.com/nsphung/mcp-snowflake-server/issues/115)) ([85982ed](https://github.com/nsphung/mcp-snowflake-server/commit/85982ed52546949a7ab6df63ad2100ac7630d1f4))

## [0.14.1](https://github.com/nsphung/mcp-snowflake-server/compare/v0.14.0...v0.14.1) (2026-07-24)


### 🧹 Miscellaneous

* **deps-dev:** bump prek from 0.4.4 to 0.4.5 in the patch-updates group ([#86](https://github.com/nsphung/mcp-snowflake-server/issues/86)) ([be96aba](https://github.com/nsphung/mcp-snowflake-server/commit/be96aba5cdfe2be70036e8515721b861707823a8))
* **deps-dev:** bump pytest from 9.0.3 to 9.1.0 in the minor-updates group ([#88](https://github.com/nsphung/mcp-snowflake-server/issues/88)) ([c7c5565](https://github.com/nsphung/mcp-snowflake-server/commit/c7c5565051468ece15d2059874f4394e572a9dca))
* **deps-dev:** bump the patch-updates group with 2 updates ([#89](https://github.com/nsphung/mcp-snowflake-server/issues/89)) ([b560d46](https://github.com/nsphung/mcp-snowflake-server/commit/b560d4600d0e43f3dc24db025184d1e5c1f3d890))
* **deps:** bump actions/cache from 5.0.5 to 6.0.0 ([#91](https://github.com/nsphung/mcp-snowflake-server/issues/91)) ([532fd9e](https://github.com/nsphung/mcp-snowflake-server/commit/532fd9ef8f53181dcd458b24134c756c7d097ab5))
* **deps:** bump actions/cache from 6.0.0 to 6.1.0 ([#94](https://github.com/nsphung/mcp-snowflake-server/issues/94)) ([966308d](https://github.com/nsphung/mcp-snowflake-server/commit/966308d2c06b7cae2e3ebf8539d8047144e1a670))
* **deps:** bump actions/checkout from 6.0.3 to 7.0.0 ([#90](https://github.com/nsphung/mcp-snowflake-server/issues/90)) ([a671905](https://github.com/nsphung/mcp-snowflake-server/commit/a671905d703fe1ef817d17daf93fc484cb27029c))
* **deps:** bump actions/checkout from 7.0.0 to 7.0.1 ([#104](https://github.com/nsphung/mcp-snowflake-server/issues/104)) ([aa078ae](https://github.com/nsphung/mcp-snowflake-server/commit/aa078ae5c2f9e5f075f03b758f5bc8e514aff734))
* **deps:** bump docker/build-push-action from 7.2.0 to 7.3.0 ([#95](https://github.com/nsphung/mcp-snowflake-server/issues/95)) ([49c09f3](https://github.com/nsphung/mcp-snowflake-server/commit/49c09f3fb9e40f8e728a41cac1920d6cce332b04))
* **deps:** bump docker/github-builder/.github/workflows/build.yml from 1.12.0 to 1.14.0 ([#98](https://github.com/nsphung/mcp-snowflake-server/issues/98)) ([cd03dc9](https://github.com/nsphung/mcp-snowflake-server/commit/cd03dc959be2d6647a0f7210835e39b42db309f9))
* **deps:** bump docker/login-action from 4.2.0 to 4.4.0 ([#96](https://github.com/nsphung/mcp-snowflake-server/issues/96)) ([bbb5d76](https://github.com/nsphung/mcp-snowflake-server/commit/bbb5d765ef2483064d70ef4fc2205fde6f4f51fe))
* **deps:** bump docker/setup-buildx-action from 4.1.0 to 4.2.0 ([#100](https://github.com/nsphung/mcp-snowflake-server/issues/100)) ([e8ee570](https://github.com/nsphung/mcp-snowflake-server/commit/e8ee570e76ca5eaa9e7415260284b79a16e5679e))
* **deps:** bump github/codeql-action/upload-sarif from 4.36.2 to 4.37.0 ([#97](https://github.com/nsphung/mcp-snowflake-server/issues/97)) ([e19cd6c](https://github.com/nsphung/mcp-snowflake-server/commit/e19cd6caa447317984f166352d93a00c92d3dad4))
* **deps:** bump github/codeql-action/upload-sarif from 4.37.0 to 4.37.3 ([#102](https://github.com/nsphung/mcp-snowflake-server/issues/102)) ([e31a2a7](https://github.com/nsphung/mcp-snowflake-server/commit/e31a2a7f745eed0dbe45ff6693fdaf2a91aa27cd))
* **deps:** bump j178/prek-action from 2.0.4 to 2.0.5 ([#93](https://github.com/nsphung/mcp-snowflake-server/issues/93)) ([cd18f8e](https://github.com/nsphung/mcp-snowflake-server/commit/cd18f8e923aec165a9353fa68643270d7ea985b6))
* **deps:** bump marocchino/sticky-pull-request-comment from 3.0.4 to 3.0.5 ([#99](https://github.com/nsphung/mcp-snowflake-server/issues/99)) ([ed903a9](https://github.com/nsphung/mcp-snowflake-server/commit/ed903a9c08f68c87215c600f7f961fd38d4b317c))
* **deps:** bump pypa/gh-action-pypi-publish from 1.14.0 to 1.14.1 ([#103](https://github.com/nsphung/mcp-snowflake-server/issues/103)) ([ebb2429](https://github.com/nsphung/mcp-snowflake-server/commit/ebb24291fc447093d02b61c4afa1934e3913c01a))
* **deps:** bump the minor-updates group across 1 directory with 3 updates ([#105](https://github.com/nsphung/mcp-snowflake-server/issues/105)) ([9c3b775](https://github.com/nsphung/mcp-snowflake-server/commit/9c3b77590f02b1ae5b1b98e878698dfb334e3436))

## [0.14.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.13.0...v0.14.0) (2026-06-18)


### ✨ Features

* **deps:** Sec Libs Update ([#85](https://github.com/nsphung/mcp-snowflake-server/issues/85)) ([dd04548](https://github.com/nsphung/mcp-snowflake-server/commit/dd04548bf2faa6acedc5b3672229540f8996b53d))
* **security:** detect dynamic SQL execution (EXECUTE IMMEDIATE, ...) [#80](https://github.com/nsphung/mcp-snowflake-server/issues/80) ([#84](https://github.com/nsphung/mcp-snowflake-server/issues/84)) ([4121c83](https://github.com/nsphung/mcp-snowflake-server/commit/4121c83d34384fe45ea9fdd2694f3846844d0138))


### 🧹 Miscellaneous

* **deps-dev:** bump mypy from 1.20.2 to 2.0.0 ([#74](https://github.com/nsphung/mcp-snowflake-server/issues/74)) ([152fb26](https://github.com/nsphung/mcp-snowflake-server/commit/152fb2675b6a0ac5e10845348566049dcf82dfa8))
* **deps-dev:** bump pytest-asyncio from 1.3.0 to 1.4.0 in the minor-updates group ([#71](https://github.com/nsphung/mcp-snowflake-server/issues/71)) ([166d8ca](https://github.com/nsphung/mcp-snowflake-server/commit/166d8ca9c8a52ad0c804e3c49c1cd522b7a5ea8d))
* **deps-dev:** bump ruff from 0.15.16 to 0.15.17 in the patch-updates group ([#81](https://github.com/nsphung/mcp-snowflake-server/issues/81)) ([887cced](https://github.com/nsphung/mcp-snowflake-server/commit/887ccedf9e0055c344bdaa9ebed82c509bb82831))
* **deps-dev:** bump the patch-updates group across 1 directory with 2 updates ([#75](https://github.com/nsphung/mcp-snowflake-server/issues/75)) ([2dcb0ad](https://github.com/nsphung/mcp-snowflake-server/commit/2dcb0ade11553c6f06b26d6361ac4228046212e0))
* **deps-dev:** bump the patch-updates group with 2 updates ([#63](https://github.com/nsphung/mcp-snowflake-server/issues/63)) ([269aecc](https://github.com/nsphung/mcp-snowflake-server/commit/269aecc244ee4bd2be6366320847139375d9b32d))
* **deps-dev:** bump the patch-updates group with 2 updates ([#66](https://github.com/nsphung/mcp-snowflake-server/issues/66)) ([cd25841](https://github.com/nsphung/mcp-snowflake-server/commit/cd2584178fc6dc3c3b7faca494e1db74b5160a70))
* **deps-dev:** bump types-pyyaml from 6.0.12.20260510 to 6.0.12.20260518 ([#64](https://github.com/nsphung/mcp-snowflake-server/issues/64)) ([3006109](https://github.com/nsphung/mcp-snowflake-server/commit/30061096a5c7769cf55213948de83afcb071b0a7))
* **deps:** bump actions/checkout from 6.0.2 to 6.0.3 ([#69](https://github.com/nsphung/mcp-snowflake-server/issues/69)) ([bfd05b7](https://github.com/nsphung/mcp-snowflake-server/commit/bfd05b70942a19ffdd59d62586a0360c793d5f35))
* **deps:** bump astral-sh/setup-uv from 8.1.0 to 8.2.0 ([#68](https://github.com/nsphung/mcp-snowflake-server/issues/68)) ([2508462](https://github.com/nsphung/mcp-snowflake-server/commit/2508462e00cdeb5a013787260e8b0dafd7a675ef))
* **deps:** bump codecov/codecov-action from 6.0.1 to 7.0.0 ([#77](https://github.com/nsphung/mcp-snowflake-server/issues/77)) ([68c1ea2](https://github.com/nsphung/mcp-snowflake-server/commit/68c1ea2f26dae8d9ab70481cafd4d7ec50e63b6d))
* **deps:** bump docker/build-push-action from 7.1.0 to 7.2.0 ([#83](https://github.com/nsphung/mcp-snowflake-server/issues/83)) ([9bdcd7a](https://github.com/nsphung/mcp-snowflake-server/commit/9bdcd7a2f9194f2a0d18616bd4bce13084fd9e3a))
* **deps:** bump docker/github-builder/.github/workflows/build.yml from 1.11.0 to 1.12.0 ([#82](https://github.com/nsphung/mcp-snowflake-server/issues/82)) ([de081e0](https://github.com/nsphung/mcp-snowflake-server/commit/de081e0d80747cc300193400da560f13976606e6))
* **deps:** bump docker/github-builder/.github/workflows/build.yml from 1.8.0 to 1.9.0 ([#62](https://github.com/nsphung/mcp-snowflake-server/issues/62)) ([7a693c2](https://github.com/nsphung/mcp-snowflake-server/commit/7a693c28b04f8e7b1101da333ad02e6bc3b29dc3))
* **deps:** bump docker/github-builder/.github/workflows/build.yml from 1.9.0 to 1.11.0 ([#78](https://github.com/nsphung/mcp-snowflake-server/issues/78)) ([87944b4](https://github.com/nsphung/mcp-snowflake-server/commit/87944b45e6e149c0188d43d0cad61f6a64621280))
* **deps:** bump docker/login-action from 4.1.0 to 4.2.0 ([#67](https://github.com/nsphung/mcp-snowflake-server/issues/67)) ([571baae](https://github.com/nsphung/mcp-snowflake-server/commit/571baaeadbb65617aa931cb934f6038fb9736bb7))
* **deps:** bump docker/setup-buildx-action from 4.0.0 to 4.1.0 ([#60](https://github.com/nsphung/mcp-snowflake-server/issues/60)) ([c82044a](https://github.com/nsphung/mcp-snowflake-server/commit/c82044aff914964fa9869c390c64c70feda50a00))
* **deps:** bump github/codeql-action from 4.35.5 to 4.36.0 ([#61](https://github.com/nsphung/mcp-snowflake-server/issues/61)) ([2d2aa66](https://github.com/nsphung/mcp-snowflake-server/commit/2d2aa66e3536b3e460d592f7cf5bbb339a20dfd6))
* **deps:** bump github/codeql-action from 4.36.0 to 4.36.2 ([#76](https://github.com/nsphung/mcp-snowflake-server/issues/76)) ([c808afd](https://github.com/nsphung/mcp-snowflake-server/commit/c808afd661dc6451c243de92a20bb14e8091856e))
* **deps:** bump mcp from 1.27.1 to 1.27.2 in the patch-updates group across 1 directory ([#70](https://github.com/nsphung/mcp-snowflake-server/issues/70)) ([a167697](https://github.com/nsphung/mcp-snowflake-server/commit/a167697977aa8ba3508b21258ce34a18dab07bc9))
* **deps:** bump the minor-updates group across 1 directory with 2 updates ([#79](https://github.com/nsphung/mcp-snowflake-server/issues/79)) ([45124fa](https://github.com/nsphung/mcp-snowflake-server/commit/45124fa23641928e3cc406997deb147da08238f0))

## [0.13.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.12.1...v0.13.0) (2026-05-27)


### ✨ Features

* **skills:** add Snowflake integration testing workflow and sample queries ([#58](https://github.com/nsphung/mcp-snowflake-server/issues/58)) ([e38bed6](https://github.com/nsphung/mcp-snowflake-server/commit/e38bed66254e41476f92387d95890bd22b6c02be))


### 📚 Documentation

* Update README key support / force new prek version ([759e5e7](https://github.com/nsphung/mcp-snowflake-server/commit/759e5e71e1779abf6ab6878aa5e5f4f603aea44c))

## [0.12.1](https://github.com/nsphung/mcp-snowflake-server/compare/v0.12.0...v0.12.1) (2026-05-21)


### 🐛 Bug Fixes

* permissions release please job level ([daf6bf1](https://github.com/nsphung/mcp-snowflake-server/commit/daf6bf14f4cf12ed11bdd698496009405d60e9aa))
* Update Python version requirement in pyproject.toml ([#48](https://github.com/nsphung/mcp-snowflake-server/issues/48)) ([0939182](https://github.com/nsphung/mcp-snowflake-server/commit/093918274349fb0572759fbf8dda59102f07444b))


### 🧹 Miscellaneous

* add OpenSSF Scorecard badge and bump codeql-action to v4.35.4 ([#46](https://github.com/nsphung/mcp-snowflake-server/issues/46)) ([de7e825](https://github.com/nsphung/mcp-snowflake-server/commit/de7e82573f2190e043505fa4f2b537f4724ded4c))
* **deps-dev:** bump ruff from 0.15.12 to 0.15.13 in the patch-updates group ([#51](https://github.com/nsphung/mcp-snowflake-server/issues/51)) ([8bf7891](https://github.com/nsphung/mcp-snowflake-server/commit/8bf78911b9ce2359d8e6fa0aec28e414edd05d89))
* **deps-dev:** bump types-pyyaml from 6.0.12.20260508 to 6.0.12.20260510 ([#49](https://github.com/nsphung/mcp-snowflake-server/issues/49)) ([c0afb38](https://github.com/nsphung/mcp-snowflake-server/commit/c0afb387487534b8248c44fcd9f488d28792d3c7))
* **deps:** bump codecov/codecov-action from 6.0.0 to 6.0.1 ([#53](https://github.com/nsphung/mcp-snowflake-server/issues/53)) ([1e13ab8](https://github.com/nsphung/mcp-snowflake-server/commit/1e13ab8148f34a2f0a8741ed11840df142420e12))
* **deps:** bump github/codeql-action from 4.35.4 to 4.35.5 ([#54](https://github.com/nsphung/mcp-snowflake-server/issues/54)) ([a5fcf38](https://github.com/nsphung/mcp-snowflake-server/commit/a5fcf3897fde95bde9c9d72f211e03aed25cc325))
* **deps:** bump idna from 3.10 to 3.15 ([#52](https://github.com/nsphung/mcp-snowflake-server/issues/52)) ([5cadb43](https://github.com/nsphung/mcp-snowflake-server/commit/5cadb436335e553ff2f187831a30e1d9ed7aa656))
* **deps:** bump j178/prek-action from 2.0.3 to 2.0.4 ([#55](https://github.com/nsphung/mcp-snowflake-server/issues/55)) ([390911b](https://github.com/nsphung/mcp-snowflake-server/commit/390911bb6d82e2eb26f143b6b1c27f5ad77fc4e3))


### 📚 Documentation

* Add OpenSSF Best Practices badge to README ([9df554a](https://github.com/nsphung/mcp-snowflake-server/commit/9df554ae00ab4097939bad85e4e88cdcf9ca69d5))
* Refactor badge layout in README.md ([#50](https://github.com/nsphung/mcp-snowflake-server/issues/50)) ([6fe77ca](https://github.com/nsphung/mcp-snowflake-server/commit/6fe77caac498afc2d0ce39bdb2a24c661c3a0598))

## [0.12.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.11.3...v0.12.0) (2026-05-13)


### ✨ Features

* Enforce conventional PR titles and harden publisher install integrity ([#44](https://github.com/nsphung/mcp-snowflake-server/issues/44)) ([fa02362](https://github.com/nsphung/mcp-snowflake-server/commit/fa0236249a8cfa069291b1e667977c0dc8ea6c6f))


### 🧹 Miscellaneous

* **deps-dev:** bump prek from 0.3.11 to 0.3.13 in the patch-updates group ([#40](https://github.com/nsphung/mcp-snowflake-server/issues/40)) ([f700f04](https://github.com/nsphung/mcp-snowflake-server/commit/f700f04512090b045440e02242f63120232a07f8))
* **deps-dev:** bump types-pyyaml from 6.0.12.20260408 to 6.0.12.20260508 ([#43](https://github.com/nsphung/mcp-snowflake-server/issues/43)) ([e17602a](https://github.com/nsphung/mcp-snowflake-server/commit/e17602a9e9abf16f03e392416ad1c8363577d18d))
* **deps:** bump mcp from 1.27.0 to 1.27.1 in the patch-updates group ([#42](https://github.com/nsphung/mcp-snowflake-server/issues/42)) ([57e387d](https://github.com/nsphung/mcp-snowflake-server/commit/57e387d5c4a4570a0c0eb2d9e2fe2465809d6de9))
* **deps:** bump urllib3 from 2.6.3 to 2.7.0 ([#41](https://github.com/nsphung/mcp-snowflake-server/issues/41)) ([ffb3e93](https://github.com/nsphung/mcp-snowflake-server/commit/ffb3e939c1f7fc912481a29beb0401b7eeeacdab))


### 📚 Documentation

* Add CodeQL badge ([784dde1](https://github.com/nsphung/mcp-snowflake-server/commit/784dde135f74ba4ff0fc107c7650dde426a66e78))
* Add Socket.dev sec badge ([a632704](https://github.com/nsphung/mcp-snowflake-server/commit/a6327046b6a3819010445fd9bf593b85ec2475e8))
* Update changelog sections ([ba2ab79](https://github.com/nsphung/mcp-snowflake-server/commit/ba2ab798c710a812a9ae93b618543806aeef8798))

## [0.11.3](https://github.com/nsphung/mcp-snowflake-server/compare/v0.11.2...v0.11.3) (2026-05-11)


### Documentation

* add CodeRabbit PR review badge to README ([#39](https://github.com/nsphung/mcp-snowflake-server/issues/39)) ([d98ff14](https://github.com/nsphung/mcp-snowflake-server/commit/d98ff14209050ae817f4a0664ab32c99468732a7))
* Add docs template issue, pr & sec ([#36](https://github.com/nsphung/mcp-snowflake-server/issues/36)) ([86648b6](https://github.com/nsphung/mcp-snowflake-server/commit/86648b6f8fdb93ec3514446d2ceb5b488d13cb22))

## [0.11.2](https://github.com/nsphung/mcp-snowflake-server/compare/v0.11.1...v0.11.2) (2026-05-06)


### Bug Fixes

* Remove provenance setting in publish.yml ([#34](https://github.com/nsphung/mcp-snowflake-server/issues/34)) ([62f911a](https://github.com/nsphung/mcp-snowflake-server/commit/62f911ae39954e755ec1f94f97c0d2d9e6bbab98))

## [0.11.1](https://github.com/nsphung/mcp-snowflake-server/compare/v0.11.0...v0.11.1) (2026-05-06)


### Features

* Enable caching and additional metadata in publish.yml ([#32](https://github.com/nsphung/mcp-snowflake-server/issues/32)) ([5f65ee2](https://github.com/nsphung/mcp-snowflake-server/commit/5f65ee225a4a22bc2db58ec992e3e509aa95a943))


### Miscellaneous Chores

* release 0.11.1 ([3620a9f](https://github.com/nsphung/mcp-snowflake-server/commit/3620a9f841371f632232d34323d8be4cbf10d158))

## [0.11.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.10.1...v0.11.0) (2026-05-06)


### Features

* Manage update with dependabot ([#26](https://github.com/nsphung/mcp-snowflake-server/issues/26)) ([778d14f](https://github.com/nsphung/mcp-snowflake-server/commit/778d14fa4ad657f93c0e43b97fcd091156264d0f))


### Bug Fixes

* chore(deps): update package + sec update ([#31](https://github.com/nsphung/mcp-snowflake-server/issues/31)) ([7bd1aa3](https://github.com/nsphung/mcp-snowflake-server/commit/7bd1aa30df064561bc75f87866caa5daaec5f6fe))

## [0.10.1](https://github.com/nsphung/mcp-snowflake-server/compare/v0.10.0...v0.10.1) (2026-05-06)


### Features

* Add docker gate via gh env / wait pypi before mcp publish ([7888c63](https://github.com/nsphung/mcp-snowflake-server/commit/7888c63d4b63bc42a17a3a731c75b680f06f5382))
* Warm docker cache for PR ([7bc2b3a](https://github.com/nsphung/mcp-snowflake-server/commit/7bc2b3a111fd3497e9502be94719d1052edbbb24))


### Documentation

* Add url docker ([ce68bfb](https://github.com/nsphung/mcp-snowflake-server/commit/ce68bfb6e1c4a2f5869e91fd675b18db16381ac2))


### Miscellaneous Chores

* release 0.10.1 ([fa5a3e5](https://github.com/nsphung/mcp-snowflake-server/commit/fa5a3e536b6d2a34a3a8810ff12cdbce1ef9783c))

## [0.10.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.9.5...v0.10.0) (2026-05-06)


### Features

* Guard release + manual retries steps ([4a6caa4](https://github.com/nsphung/mcp-snowflake-server/commit/4a6caa450ed1dfc05aa326ab4c611d6e171c4e81))

## [0.9.5](https://github.com/nsphung/mcp-snowflake-server/compare/v0.9.4...v0.9.5) (2026-05-06)


### Features

* add --exclude-json-results CLI option ([da75726](https://github.com/nsphung/mcp-snowflake-server/commit/da75726e402b5c0aacb4e6650791dd84400acba7))
* Add --exclude-json-results to reduce context window usage ([f5e2022](https://github.com/nsphung/mcp-snowflake-server/commit/f5e2022abba75a49440b5c42995cbcd70517e16f))
* Add context7.json with server URL and public key ([#12](https://github.com/nsphung/mcp-snowflake-server/issues/12)) ([1549d8d](https://github.com/nsphung/mcp-snowflake-server/commit/1549d8d2acab8f0384903f780cbbac0e4de6abdb))
* Add gh actions lint ([6f7f0c2](https://github.com/nsphung/mcp-snowflake-server/commit/6f7f0c281630a5e3b2a0ec7298fab8f413c2e62c))
* add mypy / tests / test coverage ([58c7e9a](https://github.com/nsphung/mcp-snowflake-server/commit/58c7e9a6c676696f528b0ff8fafc40d50ea4c25f))
* Add OAuth 2.0 Client Credentials flow Snowflake ([#11](https://github.com/nsphung/mcp-snowflake-server/issues/11)) ([3831899](https://github.com/nsphung/mcp-snowflake-server/commit/38318998274e17c1f37645c1777bbcc4c6d5f71a))
* Add oxfmt for json, toml, md & yml ([#17](https://github.com/nsphung/mcp-snowflake-server/issues/17)) ([fb12ec7](https://github.com/nsphung/mcp-snowflake-server/commit/fb12ec7c81b2eedfe3c333462f6dcb20658adbf9))
* Add prek as pre-commit drop-in ([#16](https://github.com/nsphung/mcp-snowflake-server/issues/16)) ([9b43e0c](https://github.com/nsphung/mcp-snowflake-server/commit/9b43e0cc8e9b6c003163b8ead556a29b6419718a))
* Add pypi publish ([d2a92e9](https://github.com/nsphung/mcp-snowflake-server/commit/d2a92e9716a1ac40289436680c928497cde5468d))
* Add PyPI shields ([6f58434](https://github.com/nsphung/mcp-snowflake-server/commit/6f58434e85b690b143d400db4ce24a1e1e361cd0))
* Add release / Tag as 0.5.0 ([31c05aa](https://github.com/nsphung/mcp-snowflake-server/commit/31c05aac7f92b3b0fff77dec05a497756192080e))
* Add ruff / mypy / pre-commit / tests / tests coverage ([2bf6dd8](https://github.com/nsphung/mcp-snowflake-server/commit/2bf6dd805ca072db4baf76c83df9b35de54c836b))
* Add ruff format/lint ([c2d5eba](https://github.com/nsphung/mcp-snowflake-server/commit/c2d5eba20d65b8b454a40901b7683b56cb7d63be))
* Add Snowflake Key Pair Auth ([1ae1b72](https://github.com/nsphung/mcp-snowflake-server/commit/1ae1b72f246283b97d04c64efe9b7caeb04dc0b3))
* Add Snowflake Key Pair Auth ([6e787bf](https://github.com/nsphung/mcp-snowflake-server/commit/6e787bfaf78927e42e6ece0b5853fdec2e103176))
* Conform to LICENCE ([93ab9b2](https://github.com/nsphung/mcp-snowflake-server/commit/93ab9b2a9e9359f8977d06a7330e91ea7693240f))
* Docker fix / harden / publish ([#18](https://github.com/nsphung/mcp-snowflake-server/issues/18)) ([ae08b0f](https://github.com/nsphung/mcp-snowflake-server/commit/ae08b0f19f228dbf54a89bbbc9567e54366592b2))
* Improve test coverage / fix release-please for uv ([f0bd7e9](https://github.com/nsphung/mcp-snowflake-server/commit/f0bd7e954da58e8955fd61513d1a4c23d6ae1864))
* Publish in MCP registry ([20864c6](https://github.com/nsphung/mcp-snowflake-server/commit/20864c6454c5479dc2e1651dd344e710b871a692))


### Bug Fixes

* distribution name ([257f72a](https://github.com/nsphung/mcp-snowflake-server/commit/257f72afc409825f0edaa2c0e10e641d7af0409c))
* fix release please component in tag ([1c6cb25](https://github.com/nsphung/mcp-snowflake-server/commit/1c6cb254a65b10644db28326c1a74b3f8200001c))
* Ignore changelog in oxfmt for release-please ([1852f36](https://github.com/nsphung/mcp-snowflake-server/commit/1852f3648afa50b1313c39a76f28c80415f7b617))
* prek for release-please ([55f8b8f](https://github.com/nsphung/mcp-snowflake-server/commit/55f8b8f43581f3b32868f664c1dd42d5e7d35c67))
* registryBaseUrl server.json manifest ([74887a0](https://github.com/nsphung/mcp-snowflake-server/commit/74887a0b0f21b70b8ee2ac96f1332fe093336e6b))
* remove old gh actions ([a68f554](https://github.com/nsphung/mcp-snowflake-server/commit/a68f5549358b36d71e3461f6f9be82e3db5aa405))
* server.json manifest version ([90a99fd](https://github.com/nsphung/mcp-snowflake-server/commit/90a99fd8e6bde94880a0785b9b92893b6c0a2dcd))
* Validate server.json local/ci ([b6f5906](https://github.com/nsphung/mcp-snowflake-server/commit/b6f5906d2f31f9ea60271f2321a499dca41f5626))


### Documentation

* Add shields ([28dbd04](https://github.com/nsphung/mcp-snowflake-server/commit/28dbd04f60d82d9271125b3cf1a27a21a39365e3))
* Add VScode / OpenCode setup ([f7c1602](https://github.com/nsphung/mcp-snowflake-server/commit/f7c160279d3d26334e0652819be259f7b810f0ca))
* Add vscode install badge ([f0006fc](https://github.com/nsphung/mcp-snowflake-server/commit/f0006fc73fec352b5592ab83a744d9aea28973bc))
* Change to MIT License ([4234914](https://github.com/nsphung/mcp-snowflake-server/commit/42349145df1d8004ed6ef5cf088d921205c937ba))
* fix links ([92a0e14](https://github.com/nsphung/mcp-snowflake-server/commit/92a0e14eeb5d321b1bbe46d115ab3a24d2ab8323))
* Revise README badges and section formatting ([#15](https://github.com/nsphung/mcp-snowflake-server/issues/15)) ([ed2e724](https://github.com/nsphung/mcp-snowflake-server/commit/ed2e72404722ec99beebeb9ad3f81b906dd56237))
* Update doc ([8550234](https://github.com/nsphung/mcp-snowflake-server/commit/8550234f905797614eb72e69cd339f8022876145))
* Update NOTICE / README links ([9153e92](https://github.com/nsphung/mcp-snowflake-server/commit/9153e92e2f68a85e83ec45cc6fb703f87892927e))


### Miscellaneous Chores

* release 0.5.0 ([8d1dcd2](https://github.com/nsphung/mcp-snowflake-server/commit/8d1dcd2bbbe05bfa254633e315626d70b4111d8b))
* release 0.5.1 ([d3dab53](https://github.com/nsphung/mcp-snowflake-server/commit/d3dab53bd036740c4b4fff7fa3735c73a8751c41))
* release 0.9.2 ([aaaf430](https://github.com/nsphung/mcp-snowflake-server/commit/aaaf43002bab54eb1f3aa9dd35bbcbb7343d149a))
* release 0.9.5 ([f0497d2](https://github.com/nsphung/mcp-snowflake-server/commit/f0497d22220cd6f72ddb1fb04fd3120fb17b909c))

## [0.9.4](https://github.com/nsphung/mcp-snowflake-server/compare/v0.9.3...v0.9.4) (2026-05-06)


### Bug Fixes

* server.json manifest version ([90a99fd](https://github.com/nsphung/mcp-snowflake-server/commit/90a99fd8e6bde94880a0785b9b92893b6c0a2dcd))

## [0.9.3](https://github.com/nsphung/mcp-snowflake-server/compare/v0.9.2...v0.9.3) (2026-05-06)


### Bug Fixes

* registryBaseUrl server.json manifest ([74887a0](https://github.com/nsphung/mcp-snowflake-server/commit/74887a0b0f21b70b8ee2ac96f1332fe093336e6b))

## [0.9.2](https://github.com/nsphung/mcp-snowflake-server/compare/v0.9.1...v0.9.2) (2026-05-06)


### Miscellaneous Chores

* release 0.9.2 ([aaaf430](https://github.com/nsphung/mcp-snowflake-server/commit/aaaf43002bab54eb1f3aa9dd35bbcbb7343d149a))

## [0.9.1](https://github.com/nsphung/mcp-snowflake-server/compare/v0.9.0...v0.9.1) (2026-05-06)


### Bug Fixes

* Ignore changelog in oxfmt for release-please ([1852f36](https://github.com/nsphung/mcp-snowflake-server/commit/1852f3648afa50b1313c39a76f28c80415f7b617))

## [0.9.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.8.0...v0.9.0) (2026-05-06)


### Features

* Add context7.json with server URL and public key ([#12](https://github.com/nsphung/mcp-snowflake-server/issues/12)) ([1549d8d](https://github.com/nsphung/mcp-snowflake-server/commit/1549d8d2acab8f0384903f780cbbac0e4de6abdb))
* Add oxfmt for json, toml, md & yml ([#17](https://github.com/nsphung/mcp-snowflake-server/issues/17)) ([fb12ec7](https://github.com/nsphung/mcp-snowflake-server/commit/fb12ec7c81b2eedfe3c333462f6dcb20658adbf9))
* Add prek as pre-commit drop-in ([#16](https://github.com/nsphung/mcp-snowflake-server/issues/16)) ([9b43e0c](https://github.com/nsphung/mcp-snowflake-server/commit/9b43e0cc8e9b6c003163b8ead556a29b6419718a))
* Docker fix / harden / publish ([#18](https://github.com/nsphung/mcp-snowflake-server/issues/18)) ([ae08b0f](https://github.com/nsphung/mcp-snowflake-server/commit/ae08b0f19f228dbf54a89bbbc9567e54366592b2))


### Bug Fixes

* prek for release-please ([55f8b8f](https://github.com/nsphung/mcp-snowflake-server/commit/55f8b8f43581f3b32868f664c1dd42d5e7d35c67))


### Documentation

* Add vscode install badge ([f0006fc](https://github.com/nsphung/mcp-snowflake-server/commit/f0006fc73fec352b5592ab83a744d9aea28973bc))
* Change to MIT License ([4234914](https://github.com/nsphung/mcp-snowflake-server/commit/42349145df1d8004ed6ef5cf088d921205c937ba))
* Revise README badges and section formatting ([#15](https://github.com/nsphung/mcp-snowflake-server/issues/15)) ([ed2e724](https://github.com/nsphung/mcp-snowflake-server/commit/ed2e72404722ec99beebeb9ad3f81b906dd56237))

## [0.8.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.7.0...v0.8.0) (2026-04-30)

### Features

- Add OAuth 2.0 Client Credentials flow Snowflake ([#11](https://github.com/nsphung/mcp-snowflake-server/issues/11)) ([3831899](https://github.com/nsphung/mcp-snowflake-server/commit/38318998274e17c1f37645c1777bbcc4c6d5f71a))

### Documentation

- Update NOTICE / README links ([9153e92](https://github.com/nsphung/mcp-snowflake-server/commit/9153e92e2f68a85e83ec45cc6fb703f87892927e))

## [0.7.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.6.1...v0.7.0) (2026-04-28)

### Features

- Add PyPI shields ([6f58434](https://github.com/nsphung/mcp-snowflake-server/commit/6f58434e85b690b143d400db4ce24a1e1e361cd0))
- Publish in MCP registry ([20864c6](https://github.com/nsphung/mcp-snowflake-server/commit/20864c6454c5479dc2e1651dd344e710b871a692))

### Documentation

- Add VScode / OpenCode setup ([f7c1602](https://github.com/nsphung/mcp-snowflake-server/commit/f7c160279d3d26334e0652819be259f7b810f0ca))

## [0.6.1](https://github.com/nsphung/mcp-snowflake-server/compare/v0.6.0...v0.6.1) (2026-04-27)

### Bug Fixes

- distribution name ([257f72a](https://github.com/nsphung/mcp-snowflake-server/commit/257f72afc409825f0edaa2c0e10e641d7af0409c))

## [0.6.0](https://github.com/nsphung/mcp-snowflake-server/compare/v0.5.1...v0.6.0) (2026-04-27)

### Features

- Add pypi publish ([d2a92e9](https://github.com/nsphung/mcp-snowflake-server/commit/d2a92e9716a1ac40289436680c928497cde5468d))

### Bug Fixes

- fix release please component in tag ([1c6cb25](https://github.com/nsphung/mcp-snowflake-server/commit/1c6cb254a65b10644db28326c1a74b3f8200001c))

### Documentation

- fix links ([92a0e14](https://github.com/nsphung/mcp-snowflake-server/commit/92a0e14eeb5d321b1bbe46d115ab3a24d2ab8323))

## [0.5.1](https://github.com/nsphung/mcp-snowflake-server/compare/v0.5.0...v0.5.1) (2026-04-27)

### Features

- add --exclude-json-results CLI option ([da75726](https://github.com/nsphung/mcp-snowflake-server/commit/da75726e402b5c0aacb4e6650791dd84400acba7))
- Add --exclude-json-results to reduce context window usage ([f5e2022](https://github.com/nsphung/mcp-snowflake-server/commit/f5e2022abba75a49440b5c42995cbcd70517e16f))
- Add gh actions lint ([6f7f0c2](https://github.com/nsphung/mcp-snowflake-server/commit/6f7f0c281630a5e3b2a0ec7298fab8f413c2e62c))
- add mypy / tests / test coverage ([58c7e9a](https://github.com/nsphung/mcp-snowflake-server/commit/58c7e9a6c676696f528b0ff8fafc40d50ea4c25f))
- Add release / Tag as 0.5.0 ([31c05aa](https://github.com/nsphung/mcp-snowflake-server/commit/31c05aac7f92b3b0fff77dec05a497756192080e))
- Add ruff / mypy / pre-commit / tests / tests coverage ([2bf6dd8](https://github.com/nsphung/mcp-snowflake-server/commit/2bf6dd805ca072db4baf76c83df9b35de54c836b))
- Add ruff format/lint ([c2d5eba](https://github.com/nsphung/mcp-snowflake-server/commit/c2d5eba20d65b8b454a40901b7683b56cb7d63be))
- Add Snowflake Key Pair Auth ([1ae1b72](https://github.com/nsphung/mcp-snowflake-server/commit/1ae1b72f246283b97d04c64efe9b7caeb04dc0b3))
- Add Snowflake Key Pair Auth ([6e787bf](https://github.com/nsphung/mcp-snowflake-server/commit/6e787bfaf78927e42e6ece0b5853fdec2e103176))
- Conform to LICENCE ([93ab9b2](https://github.com/nsphung/mcp-snowflake-server/commit/93ab9b2a9e9359f8977d06a7330e91ea7693240f))
- Improve test coverage / fix release-please for uv ([f0bd7e9](https://github.com/nsphung/mcp-snowflake-server/commit/f0bd7e954da58e8955fd61513d1a4c23d6ae1864))

### Bug Fixes

- remove old gh actions ([a68f554](https://github.com/nsphung/mcp-snowflake-server/commit/a68f5549358b36d71e3461f6f9be82e3db5aa405))

### Documentation

- Add shields ([28dbd04](https://github.com/nsphung/mcp-snowflake-server/commit/28dbd04f60d82d9271125b3cf1a27a21a39365e3))
- Update doc ([8550234](https://github.com/nsphung/mcp-snowflake-server/commit/8550234f905797614eb72e69cd339f8022876145))

### Miscellaneous Chores

- release 0.5.0 ([8d1dcd2](https://github.com/nsphung/mcp-snowflake-server/commit/8d1dcd2bbbe05bfa254633e315626d70b4111d8b))
- release 0.5.1 ([d3dab53](https://github.com/nsphung/mcp-snowflake-server/commit/d3dab53bd036740c4b4fff7fa3735c73a8751c41))

## 0.5.0 (2026-04-27)

### Features

- add --exclude-json-results CLI option ([da75726](https://github.com/nsphung/mcp-snowflake-server/commit/da75726e402b5c0aacb4e6650791dd84400acba7))
- Add --exclude-json-results to reduce context window usage ([f5e2022](https://github.com/nsphung/mcp-snowflake-server/commit/f5e2022abba75a49440b5c42995cbcd70517e16f))
- add mypy / tests / test coverage ([58c7e9a](https://github.com/nsphung/mcp-snowflake-server/commit/58c7e9a6c676696f528b0ff8fafc40d50ea4c25f))
- Add release / Tag as 0.5.0 ([31c05aa](https://github.com/nsphung/mcp-snowflake-server/commit/31c05aac7f92b3b0fff77dec05a497756192080e))
- Add ruff / mypy / pre-commit / tests / tests coverage ([2bf6dd8](https://github.com/nsphung/mcp-snowflake-server/commit/2bf6dd805ca072db4baf76c83df9b35de54c836b))
- Add ruff format/lint ([c2d5eba](https://github.com/nsphung/mcp-snowflake-server/commit/c2d5eba20d65b8b454a40901b7683b56cb7d63be))
- Add Snowflake Key Pair Auth ([1ae1b72](https://github.com/nsphung/mcp-snowflake-server/commit/1ae1b72f246283b97d04c64efe9b7caeb04dc0b3))
- Add Snowflake Key Pair Auth ([6e787bf](https://github.com/nsphung/mcp-snowflake-server/commit/6e787bfaf78927e42e6ece0b5853fdec2e103176))
- Conform to LICENCE ([93ab9b2](https://github.com/nsphung/mcp-snowflake-server/commit/93ab9b2a9e9359f8977d06a7330e91ea7693240f))

### Bug Fixes

- remove old gh actions ([a68f554](https://github.com/nsphung/mcp-snowflake-server/commit/a68f5549358b36d71e3461f6f9be82e3db5aa405))

### Documentation

- Add shields ([28dbd04](https://github.com/nsphung/mcp-snowflake-server/commit/28dbd04f60d82d9271125b3cf1a27a21a39365e3))

### Miscellaneous Chores

- release 0.5.0 ([8d1dcd2](https://github.com/nsphung/mcp-snowflake-server/commit/8d1dcd2bbbe05bfa254633e315626d70b4111d8b))
