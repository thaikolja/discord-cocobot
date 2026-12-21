# Changelog

From time to time, a new coconut falls from the tree, and we need to update the changelog. This file serves as a historical record of all changes made to the project, including new features, bug fixes, and improvements. Each entry is categorized by version number and includes a brief description of the change. You're all developers; you know how this shit works.

## v4.0.0

### What's Changed

*A lot of changes in this version were committed to v3.9.0. This is the official v4.0.0 with all changes integrated.*

* feat(release): ship leave cog and refuse a PostgreSQL DATABASE_URL [049b6a9](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/049b6a92ffd43f8e011238d8a8fbd4913a37d38c)
* feat(docs): build static site and update how-to documentation structure [f1b8428](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f1b8428db514cb7ea873b6e3d0a07af069595b8b)
* refactor: remove deprecated scripts and unused files; add new prompt files for translation and summarization [1ae038d](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/1ae038d236beb26c42f6bc542ee62c2473e5bda0)

---

## v3.9.0

### What's Changed

* docs(changelog): tidy intro and v3.9.0 entries, add server icon [d4e4c6a](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/d4e4c6af1ad1933a108e8875b767c3487095451b)
* docs(changelog): link translate embed to e4f25b4 and language labels to d6182b3 [02cef53](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/02cef53c5ac3f39f287d507298962ebb0eff6f3c)
* feat(translate): show input and output in a stacked embed [e4f25b4](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/e4f25b4ef38938c4fa1adc97087b2d3c98b3d3be)
* feat(translate): show input and detected languages [d6182b3](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/d6182b3ed3e2aec63170c153126f7d5b26182156)
* docs(changelog): link public leave default-off to 78049f6 [4556ce9](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/4556ce9b38ffac3aef360ad98fd4a2be86deaee2)
* fix(leave): default LEAVE_PUBLIC_ANNOUNCEMENTS to False [78049f6](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/78049f69a05c7878e457e11ae451ed7fcd68fbb2)
* chore(leave): set LEAVE_PUBLIC_ANNOUNCEMENTS example to False [3ec8d9a](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3ec8d9a980d27183c5dbcf44f40db62f645c9212)
* docs(changelog): link public leave toggle to 82f4817 [7d09003](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/7d09003dd4e3b334b5abb7d31147fe30a77ab438)
* feat(leave): toggle public leave lines with LEAVE_PUBLIC_ANNOUNCEMENTS [82f4817](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/82f4817f55f9c68d65cb5ac002e0ec6fe91f8d5c)
* docs(changelog): update v3.9.0 entries to remove backticks around commit hashes [53ef5a3](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/53ef5a3761d5d60fdb7e76e36c5bcc29da7895e7)
* docs(changelog): link deploy reset fix to 91520e9 [01fccbb](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/01fccbbbb708b07ada403d27aace8dc3953930ef)
* fix(deploy): reset origin/main on the host so dirty .env.example cannot block pull [91520e9](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/91520e98bbf9a724330af3944e65628fb7f556e1)
* docs(changelog): link production deploy path to 12602ab [6e4b01e](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/6e4b01e8b5f7a99ddce1948144f63eff262550cf)
* chore(release): document v3.9.0 GitLab main → deploy.sh Docker path [12602ab](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/12602ab255335bae333f266003cea945019da488)
* docs(changelog): link /unwarn command change to b487f3d [3f0aba0](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3f0aba0f3a2079a58afc0b3c1e055bf53594e3df)
* feat(warn): replace resetwarnings with /unwarn and drop /reset-reminder [b487f3d](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/b487f3d47b8a1d813494ae879e0d923fdaca93a6)
* docs(changelog): link prefix-ignore and info-card debounce to 21e0917 [3bd19e5](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3bd19e573bdaadafa35c86512d1766e5258cf8e1)
* fix(commands): ignore prefix text and debounce the @cocobot info card [21e0917](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/21e091720b3709d9a27a176e699b29693104ed44)
* docs(changelog): link prefix-command removal to 2cbe20b [62abefc](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/62abefcadeb28453fbd768b7193ce31783e93f57)
* fix(commands): drop all prefix commands and send the @cocobot card once [2cbe20b](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/2cbe20b3059f630c7f424c81a915f698e9fa1fc3)
* docs(changelog): link last-channel leave routing to 856854a [09a5367](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/09a53672b526b2b96e2cee2e06b8a793f69dde07)
* feat(leave): post fun leave lines in the member's last text channel [856854a](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/856854a10f8dc8bf2c6116816af2215774ebe0e1)
* docs(changelog): link v3.9.0 permission-denied fix to a93d4c0 [8a1d44e](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/8a1d44edeb3e701ebf63cf7589bdc42abaecc11e)
* fix(permissions): send permission denials as ephemeral replies only [a93d4c0](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a93d4c05ce92f3f0752c25dd36cbf93a99f0be66)
* feat(leave): prefix leave lines, 10 Imperium codas, staff simulate, #logs [8aef0e2](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/8aef0e2397dccbdcbb1169a84ab2e69218a364a0)
* fix(summarize): stop @mentioning the user after a successful summary [eeb49d1](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/eeb49d1ad10d4cb291455abd4f7901a48519c92d)
* fix(release): make v3.9.0 production-ready for Docker and docs [da78505](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/da78505513eb25fe5fd32af018ce592419c1e9f5)
* docs(changelog): ship leave announcements as v3.9.0 and restore 3.6–3.8 history [99b2bc2](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/99b2bc29b03a53e0e84e62ff6dff1d01c431d94c)
* fix(warn): restore /warn and /resetwarnings from main [68d1cb2](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/68d1cb2e2b07c791328f3cc872481cf41ff371bb)
* chore(release): bump version 3.5.3 → 3.9.0 [5e283b3](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/5e283b33403d3dfbe42922f6e5f75782f6bf948d)
* test(release): add failing v3.9.0 ship-metadata guards [c15dec0](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/c15dec066f1283ecabb405a2e8e10dbcb97e74cf)
* feat(leave-notification): remove `monitoring.py` and `rate_limit.py` as unused legacy utilities [a7ec8ef](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a7ec8ef97f8a3e0f5f33830913e35ad953af5f0f)
* chore: implement leave announcements and remove AI jail functionality [ee5f173](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/ee5f1732695f7bfaa0c18e72b2f6965d9cf1a808)
* chore: remove unused files and cleanup `.dockerignore` [2148d46](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/2148d4649ac953268feaba9bb7bfc49be174bae7)

---

## v3.8.0

### What's Changed

* chore: add `RecapCog` for AI-powered user message roasting [3afdf3b](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3afdf3b89dfa9a52073e4732b1e68a6b2a011147)

---

## v3.7.0

### What's Changed

* chore: implement per-feature AI configuration and asyncio improvements [a0b58c9](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a0b58c9f72515144270248af90bfee9194f96c7c)
* chore: update env handling in Docker Compose and deployment script [dcf6fc9](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/dcf6fc97da0cd3cdc648f22cb188f6c290c1fef5)
* chore: update env handling in Docker Compose and deployment script [29dff13](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/29dff1375ba17d1467b18b2c01b37c8fa528cf12)
* chore: update env handling in Docker Compose and deployment script [221939d](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/221939d86daa710e08dea1b6c58ded455c83930d)
* chore: update CI to use debian image and enable strict host key checking [e566678](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/e566678d71cf3e0575fcca9e2742d72664bb5fc3)
* chore: update CI to use debian image and enable strict host key checking [2d4e3ad](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/2d4e3ad857baf9e8253d8776cf63aa021db3485c)
* chore: update CI to use debian image and enable strict host key checking [cda513e](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/cda513e807da771c092faa7f78c6f2b4251a3540)
* chore: update CI to use debian image and enable strict host key checking [34ae2f1](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/34ae2f122185928bf0f884389e8b9ddef7b3842d)
* chore: update CI to use debian image and enable strict host key checking [28d788c](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/28d788cf853449b80d89c3fe8ffad14d1b9acb60)
* chore: update CI to use debian image and enable strict host key checking [65fae0a](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/65fae0a0c9a01a071594fae4ccc977888f0e7e2c)
* chore: remove `on.sh` script and update directory paths for consistency [13a8caa](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/13a8caa016c90bcd58f959bb2c9534cda3d3bef0)
* chore: remove `on.sh` script and update directory paths for consistency [b066b99](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/b066b99d3ae6d15342530db8b3357c23e8cfc68e)
* chore: remove `on.sh` script and update directory paths for consistency [f7e8593](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f7e8593174d906d84b9b5ee796aa47567d0ae05a)
* chore: remove `on.sh` script and update directory paths for consistency [bee30e8](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/bee30e88f7bfb1170c5252d60e9eacb7187dfb35)
* chore: remove `on.sh` script and update directory paths for consistency [733aace](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/733aace947211a1e46dd13481493fa0466dbd09e)
* chore: update .gitignore and add AGENTS.md with project documentation [1ab20ef](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/1ab20ef1615e04f9be9a80880c027ca2c61b9f52)

---

## v3.6.0

### What's Changed

* feat: implement moderator warning system [24dfa05](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/24dfa0576147deb0a317e74bac27812c3cdbd500)

---

## v3.5.3

### What's Changed

* chore: update .gitignore to exclude additional files [5c9845d](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/5c9845ded2d8e9cfb23b147311a2e833828dd7cf)
* docs: update AGENTS.md [628a798](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/628a79893f99d06ca296e8b50471ca3d5a06abf4)
* chore(release): release v3.5.3 [ead801c](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/ead801ce205a4eb64186274235613d772bee9121)
* fix(deploy): correct path [f5e6159](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f5e6159453c72f4c162b6a4859c7c4fbf61e6c9e)
* docs: update AGENTS.md, CHANGELOG.md, README.md for v3.5.2 changes [7d051db](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/7d051dbd79141cab14f0d05c55d89b8cdad24b7c)
* feat(summarize): cap output and switch the model [a70ba8d](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a70ba8dd4b65b70481634208f269955f5caf04ac)

---

## v3.5.2

### What's Changed

* chore(release): release v3.5.2 [f6d8dc8](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f6d8dc879b328de71adeb627b8d9a8e30ce18603)
* chore: update CI configuration and test setup [d93250a](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/d93250a2fd83b5a2f973d3df5a8915ba4a75b314)
* docs: update README for version 3.5.2 [1ea25d2](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/1ea25d2ba80a3a9e330334cc37e266f3e3af3ee1)
* chore: update changelog and README for version 3.5.2 [79218f1](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/79218f1891de1d5fc0fd64e930af3c592d13eed2)
* feat: enhance /translate command with auto-detection and normalization [3335c6b](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3335c6b567933d85c72d38ec8b0f47747a73669b)
* feat: auto-detect Thai/English in /translate [f18ef58](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f18ef588eac3541a054ffaa41477c515b7d14132)
* refactor: update provider from Google to Gemini in helper function [3e69926](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3e699263699f6a077bdc040c523924b30097d7f1)
* refactor: migrate AI providers to Gemini and DeepSeek, remove legacy code, and... [f3a298e](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f3a298e918934b8eee6853c38240da6d57dca70e)

---

## v3.5.1

### What's Changed

* refactor: migrate AI providers to Gemini and DeepSeek, remove legacy code, and... [8285f80](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/8285f8035cf04df93878f5a812f690df47f08c88)
* feat: default /pollution and /weather to channel name [4e12be8](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/4e12be88f5844906a53251adcd1a5ea4ccab9a77)
* chore(release): release v3.5.0 and improve jail command feedback and clean up tests [aad6c42](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/aad6c4294eb4261acf9adb1d17f9b440e116584b)
* chore(release): release v3.5.0 and improve jail command feedback and clean up tests [465f64c](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/465f64ca304d6699dadf54e19edc43cada0c76ef)
* chore(release): release v3.5.0 and improve jail command feedback and clean up tests [c83d2ef](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/c83d2ef6663b7f109e97aedb52e08d1208388154)
* chore(release): release v3.5.0 [12a66e6](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/12a66e6de4a3e2f028d2411b53be74bfe4cdbbc6)
* feat: extend APIConfig with `google_gemini_model` and enhance key validation [c0a4142](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/c0a4142b333f9371a2e840f5162f3395aae090c7)
* chore: update `.env.example`, AI configuration, and copyright details [b946d31](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/b946d3141267563e95ca0cc66c1e8db2a6282d8c)
* feat: add JailCog for managing jailed users and updated SVG assets [e1e8e9f](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/e1e8e9f011caebfa2df621a70ed32835c5b194a0)

---

## v3.5.0

### What's Changed

* chore(release): release 3.5.0 [d98b236](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/d98b2369130b3ddfb02dcad03b3012f7153b2525)
* feat: add JailCog for managing jailed users and updated SVG assets [670fd7d](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/670fd7da52f80754c42a09eeb06903489a36601d)

---

## v3.4.0

### What's Changed

* chore(release): update 19 files for v3.4.0 [4faf437](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/4faf437a90bc2a91b1735be19d791d579d328d86)
* refactor: optimize SummarizeCog tests and enhance summarization logic [35d0425](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/35d0425767ef1120b2d3238d57349b9df24326da)
* refactor: optimize SummarizeCog tests and enhance summarization logic [f9c5e05](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f9c5e05c1f3027ca20d87409767d28e062da9b60)
* feat: add summarize command and tests for chat summarization [da14ce8](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/da14ce818b4ce879a9920a7dec705200247a4404)

---

## v3.3.1

### What's Changed

* fix: update timestamp handling for Bangkok timezone [cfa62a9](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/cfa62a9b3fa9c4d32588d7933cbd2cfa6c6e00e3)
* fix: update timestamp handling for Bangkok timezone [2bb52e6](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/2bb52e68a87917bb89265c52bb3ef2294f40ad77)
* fix: correct timestamp display in pollution command [1c69809](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/1c69809466a35eba4c721fca24eef7f0238f00ad)
* chore: remove Clavix and Qwen files [a303135](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a3031359d5804b15a6998b763e41ab24c8b49067)

---

## v3.3.0

### What's Changed

* refactor: clean up redundant comments, improve API config, and remove deprecated keys [dd5d2e8](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/dd5d2e8411d58b2d2cd48ead726b159ae499d107)

---

## v3.2.0

### What's Changed

This release is the same commit as v3.1.0.

---

## v3.1.0

### What's Changed

* chore: update database schema and add psycopg2 dependency [6f22b53](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/6f22b5376bdffb45ab69508e208e72233aac7f59)
* chore: update database schema and add psycopg2 dependency [9eb5ce8](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/9eb5ce8f7a4eb60e1c251229112aed252906f8af)
* chore: update database schema and add psycopg2 dependency [2b05a52](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/2b05a52c8ab28eebc3bf0e1a620c7fc1377ea345)
* chore(release): update 54 files for v3.1.0 [3e274be](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3e274be429ac1d29060ec1cab31c76a2f55286d9)

---

## v3.0.0

### What's Changed

* refactor: remove redundant README copy and enhance test coverage [85ce44f](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/85ce44ff199867129be692a09b1666b3f401e4b4)
* feat: enhance cocobot deployment and README [3835da6](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3835da6f2c6c857f613e237729ddc68514bdd067)
* fix: correct directory path checks in deployment script [9367a72](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/9367a72bc7c0f152b71e71e0eca3c154bcb6beb4)
* fix: update directory path in deployment script [1457f9d](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/1457f9dbd8b7a3feba17526eef6c394aa9354ab5)
* fix: update directory path in deployment script [edfb16d](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/edfb16d0559469486e55cd1c71f167595c908e8e)
* fix: update directory path in deployment script [b0961f6](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/b0961f61f73cca394ef4d316f5d78c152e4be176)
* fix: update directory path in deployment script [b5443ac](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/b5443acb6f990e29fdaaad895998d0acd981a79c)
* feat: add deployment script for cocobot [515965f](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/515965ff586d4d55a2b4d40d079226a0537db11f)
* feat: update .gitignore to include additional patterns [74dfc19](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/74dfc195010bb114c95c87875518f78bbe07c4fb)
* feat: update configuration and add Docker deployment guide [b739d6b](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/b739d6be5bf8dca72240f6506363e13bec907432)
* feat: update configuration and add Docker deployment guide [8d5d552](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/8d5d552eac1cecc057f9d388ff2f98d601f353be)
* feat: enhance testing environment configuration [8743124](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/8743124f53a9010f5d9104e583e03c2100c2812f)
* feat: update deployment scripts and improve documentation [7d25ec0](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/7d25ec08e522d1de5d1cc165aa05ce0da02f4417)
* feat: update deployment scripts and improve documentation [7a4e1f5](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/7a4e1f50ea1013d6ee2ce98050cfc50b5e886630)
* feat: update version to 3.0.0-beta.1 and improve deployment script [5c73a43](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/5c73a434aa5134b7a7fb45b09c03183fabe9e174)
* feat: add comprehensive documentation and deployment guides [92576a8](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/92576a85796c64f6dd88726f255b9adb0055308f)
* feat: enhance security checks and update test cases [c3ddd3c](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/c3ddd3c4c9e33b9de2d885ef4ed15354fd191333)
* feat: enhance bot run method and improve logging setup [a176a80](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a176a8096477da53270ef9db96c7ec005552062a)
* refactor: restructure bot initialization and improve caching logic [afd1da3](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/afd1da3f4af37ae591c6093c14d582cbf47e5626)
* feat: add configuration management and logging setup [e3161f0](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/e3161f07c2146dac58ec4aa3a5275e909fdff33e)

---

## v2.3.3

### What's Changed

* chore: update changelog and fix version number [3829498](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3829498758e902190ce3fe47a9b8d75185030d25)
* feat(visa): add nationality reminder feature for #visa channel [3f76d1d](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3f76d1ddd7c7d42718552a08e8216634b226b934)
* feat(visa): add nationality reminder in visa channel, improve Cocobot info trigger, and update .gitignore [e9d8c43](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/e9d8c43d6ed1b6bb7465af9623393d67f12def63)
* refactor(time): remove /locate feature, refactor /time command to use aiohttp and add logging [bed4615](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/bed46152b6cc27577674fd429f1f935085456856)
* feat(events): add tribute for @Nal, improve cooldown logic, and clarify code comments [35c4dda](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/35c4dda0ac11dc92e09dee6384fb7e6621a978a1)

---

## v2.3.2

### What's Changed

* feat(events): add tribute for @Nal, improve cooldown logic, and clarify code comments [f6d833c](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f6d833c2ef91a16d563d3ab5807f0a77ed865348)
* feat(events): add tribute for @Nal, improve cooldown logic, and clarify code comments [6bf0240](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/6bf0240e4c49c11d8cef667ba17b320d4b104855)

---

## v2.3.1

### What's Changed

* feat(weather): add automated tests, improve toggle functionality, and update version to 2.3.1 [3d15924](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3d159248f6534bac6c2f7f5776440471b5660e82)
* fix(weather): repair the /weather edit button [d7dc0b9](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/d7dc0b9421ba161bde5a7dee4ddc1615fc1b662b)
* feat(weather): switch to MIT license and enhance weather feature [16e421f](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/16e421fc2709eae2d6f6f862da3320a1b9bcf89d)
* feat(weather): switch to MIT license and enhance weather feature [0695f46](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/0695f46fe145002324b37517bcbc680e53f4afe1)
* docs: comment the config and update README.md [9cc7590](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/9cc75905dc4335d7ed3c7066605803476871618c)
* chore: minify JSON, comment bot.py, and compress or remove assets [0d83b47](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/0d83b475da1f22b7d6cc878ade62ebea4493a0bb)
* chore: empty checkpoint [61c8352](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/61c8352fba6ec3604f761599bc1b4ed75d06a047)
* feat(weather): add automated tests, improve toggle functionality, and update version to 2.3.1 [3658b3c](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3658b3c3b30bdc22e364102687613f4b65b0e268)
* fix(weather): repair the /weather edit button [668c4a5](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/668c4a55b18857b652e936ee2940fb1bd1fa1595)
* feat(weather): switch to MIT license and enhance weather feature [a45e2a4](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a45e2a4aac6ff4a3570c20bd99f1fb81cff650d1)
* feat(weather): switch to MIT license and enhance weather feature [e4b547f](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/e4b547faa0f508069eea58f688ef35195c9ccf61)
* docs: comment the config and update README.md [abbe655](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/abbe6554c3a0d2f65accec9ba6c005a0b7889a68)
* chore: minify JSON, comment bot.py, and compress or remove assets [7c1a9f0](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/7c1a9f038658369beff0fb6c46de107dd131e612)
* chore: empty checkpoint [9bd251c](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/9bd251cf127864d6f68b82273518d257f1d52836)
* docs(license): add LICENSE [5ed2ec2](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/5ed2ec2abe96eaf9dced348bec181efc08afb1f5)

---

## v2.3.0

### What's Changed

* chore(release): update 44 files for v2.3.0 [366820f](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/366820fc8f95fb5d37cffc72d65bdf60fe3be708)
* docs(license): add LICENSE [1bf3608](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/1bf3608b36cc3233aba93d0445445054fa1055de)
* chore: empty checkpoint [51e12b5](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/51e12b56c6892df2ec6729c76c54656cdc799d63)

---

## v2.2.1

### What's Changed

* feat: adjust prompts and add a test [7cc3073](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/7cc307318e108e6650fbb2f2ed675f72578766d7)
* feat(llm): adjust Gemini [800680a](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/800680a0d150e8163dee738156d295059cf6550f)
* refactor(llm): change AI provider to Google 2.0 Flash for AI-related commands [85439b9](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/85439b974660f674e69bef788fb35d9fda373f0b)
* refactor: change AI provider to Google 2.0 Flash for AI-related commands [691ae99](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/691ae996cbb0405d60161b25793a2533e9771088)
* feat(quiz): add a working /quiz prototype [c6e8ce8](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/c6e8ce8a5a34ef39ddf85d9c59f23e8d4e6b0f9a)

---

## v2.2.0

### What's Changed

* chore(release): update 9 files for v2.2.0 [a5fd06c](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a5fd06c86e8a73a9676524997d1d675d2ac35613)
* chore(release): update 13 files for v2.0.2 [913117e](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/913117e4ca1f6e717307c6bf7428bb48194e69c8)
* feat(llm): add tested SambaNova support [0ba4a56](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/0ba4a56dadf24a6e016c005e1e0dde493f38cd8d)
* chore(release): update 14 files for v2.0.2 [792573a](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/792573ab2f0e2dd99c59cb7c448e379b1335ad31)
* refactor: change LLM providers [96f2b5e](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/96f2b5e3ac0f202239538b796ad49ca5defd507b)
* chore: delete .idea [82c5e09](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/82c5e09fc0dddd3cd8621eee062a46f7697e94ba)
* chore: delete .run directory [9d6d66c](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/9d6d66c3ced19d78d7de14732401b935fb099fe5)

---

## v2.0.1

### What's Changed

* chore(release): update 4 files for v2.0.1 [d99a681](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/d99a681abece537e8d1e97e0f3bfbff7d4184a82)
* chore: update 6 files [4cf78c4](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/4cf78c4d4bdf9da1f1bc8c87aa06867c1d63148b)
* docs(readme): update README.md [6f39a27](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/6f39a276baee855e250a961201d1612969d1f7e4)
* test(deploy): update tests [d7b4a7e](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/d7b4a7ef099b1a0ca7d56f630d20dc3e3f20ae52)
* test(translate): update tests [34a1b02](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/34a1b026707de1356d437c7505b1ed1361beb6d5)
* refactor(llm): change AI provider to Perplexity Sonar Pro [7b52e53](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/7b52e534f1e8fb55cef554a71436e751fdd95a6a)
* feat: add Bash commands for on/off [77862f2](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/77862f2f8adcbff038348fe5892bfc49c046d075)
* chore(release): update 6 files for v2.0.0 [aef07ff](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/aef07fff1e5e436cf5025ea1f23d217576a14b67)
* test: update test [da29f70](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/da29f7082672b435812c949a9be2bec7c0d95b23)

---

## v2.0.0

### What's Changed

* chore: move the project from the server to GitLab [f97ab83](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f97ab83e3688bbc8318173dd00aca49484d69ca0)
* chore(deploy): update .gitignore and deploy.sh [f21e870](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f21e8707f40b84cebfcc758fcc2c65cd4d3fd8b7)
* chore(readme): update workspace.xml and README.md [a332e9f](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a332e9ffb4c7cb22788b2a94056e35ba4f5d4965)
* chore: update IDE project files [e106182](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/e1061820cf6337a8a5eeb41afc6463c8c32822a2)
* chore(deploy): update .gitlab-ci.yml, workspace.xml, and deploy.sh [0be3962](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/0be39625c5a295b409d1d699aac7dce0f9826b7b)
* chore(deploy): update .gitlab-ci.yml, workspace.xml, and deploy.sh [f65296e](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f65296e08f95b20c0225b4ab786495883e4e5425)
* chore(release): update 23 files for v2.0.0 [03ade8b](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/03ade8bf2de92c8448afbe6b1fc96f5360e04d37)
* chore: update 14 files [ae6b121](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/ae6b121872ae7199b9d0f565ba02975f4e4c3eb3)
* feat(events): `tate` mention returns gif [d88dded](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/d88dded65f7c0158799c22242aab855e00d8be5a)
* feat(locate): change the /locate API to Google [76f2fd3](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/76f2fd3a2874e872794c6160bb85f43c7aa33d55)
* refactor(translate): split into `translate.py` with DeepSeek R1 to test output quality [6283f8c](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/6283f8c7b77ef967c7caefe4b06cec7d52418dd9)
* feat(locate): add `/locate` command, docs and inline-comments for other commands [28ea5a5](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/28ea5a56733e328314dc03fb2248b17bb4071c57)
* feat(transliterate): add a UseAI class for Groq, GPT-4o-small, and Google Flash 2.0 for transliteration [5576d56](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/5576d56d02a8b3c12cb5078a7d8bae71ef5d0325)
* feat(weather): finish `/exchangerate`, `/weather` [333b377](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/333b377466bbd3082eed24b2894f4cf14e576146)
* feat(time): finish `/time` [0219cd3](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/0219cd3f17faa6bfc271258977b414d762f1a485)
* feat(weather): rebuild v2 around /time and /weather [bc1f20a](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/bc1f20a49d8b01d455dc4940cc28feed606adf47)
* chore: update 9 files [d317812](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/d3178124fb1fa3744a8a90a629e8a05bf226ca4d)
* chore: update 31 files [2e1eaab](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/2e1eaab7a4252278d53217b633defeeb1339840a)
* chore(deploy): update deploy.sh, off.sh, and on.sh [63e7dc7](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/63e7dc789f1ed176784ef35384ed67cac9e424a6)

---

## v1.2.4

### What's Changed

* chore(release): update 5 files for v1.2.4 [e4e0ed7](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/e4e0ed790275c67fcaf2fcca2cbb3d5334987aeb)

---

## v1.2.3

### What's Changed

* chore: update test.txt [25fd814](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/25fd81462b1fde8b0c3c386db6759afee953e5a8)
* chore: update bot.py and test.txt [97374f4](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/97374f4fed5ba901c7f8adff9295e38cf2b2b3df)
* docs(changelog): update CHANGELOG and CONTRIBUTING [27a03d5](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/27a03d5a8cceacfe6e356535ea3abcea5017795f)
* ci: update .gitlab-ci.yml [777e348](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/777e348e7984736d734a5fb99000ebf36482cec6)
* chore: update bot.py [336a762](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/336a762ec715f044f0aa15c5a5bf17693b5ab110)
* chore(release): update 6 files for v1.2.3 [a8267b3](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a8267b37b1940185e42a879bf9edbd2bc196f457)
* chore: update x [4e1d85c](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/4e1d85c9e5d7fd2ba174f8be82c758af019e7ce3)
* chore: update x [642676e](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/642676e52cb3b0105b76d9a6a7c764bab81f9e89)
* docs: clean up HELLO.md [b20ab1b](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/b20ab1b4d67ad08302cb4017a978892157300bd0)
* docs: update HELLO.md [96be41a](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/96be41a0337bfd57f703900ed030c52fbcbf1ef9)
* chore(deploy): update deploy_script.sh [5d40306](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/5d403061d78904135621638fbfc8d69ee4ef5f61)
* chore(deploy): update CHANGELOG, deploy_script.sh, and yay.txt [36d1485](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/36d1485ac0c18f2038e5142f70ed32c1e23bb351)
* ci: update .gitlab-ci.yml [1c4525c](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/1c4525c2ebcb3c1b424b9cf6f5f1107301eedfb8)
* chore(deploy): update .gitlab-ci.yml and deploy_script.sh [e197d91](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/e197d918cf5350466af469cdb89febdddb448f68)
* chore(deploy): update .gitlab-ci.yml and deploy_script.sh [a566499](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a5664999e989fff3ad9c3de470b39a49d6bdfde8)
* chore: update yay.txt [8cf003b](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/8cf003b04291409a3c6a83bd1109bbd610a2e43b)
* chore(release): update 4 files for v1.2.3 [d3ee2a6](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/d3ee2a62aab51cde85bf97653ad9938e3cf39976)
* ci: update .gitlab-ci.yml [e0f2bd4](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/e0f2bd4b618df77a1d39d8c01d049871175819e6)
* chore: update test.txt [c2a4eb3](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/c2a4eb3c10ff9858dafd2213dd1902198153e74a)
* ci: update .gitlab-ci.yml [d0db143](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/d0db143454b2563b272066121a50e4a08388b86f)
* ci: update .gitlab-ci.yml [08b11e8](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/08b11e88625934a5d690aa8512541562b586a9eb)
* ci: update .gitlab-ci.yml [39d5e71](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/39d5e712c5253928d1691e0bf1f9dd63b04e0cea)
* chore(deploy): update deploy_script.sh [0079d53](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/0079d53b0becf99c31290fa08298b5f504c0e3c9)
* ci: update .gitlab-ci.yml [27b023e](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/27b023e73b54e471330f4723b245033af815b3fb)
* ci: update .gitlab-ci.yml [a7a6928](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a7a69280455998a9d80e1b1a1949ea3aaff4718d)
* ci: update .gitlab-ci.yml [faa6d13](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/faa6d13a4e0c8052274be7751fb175d8d6c48762)
* chore(release): update 4 files for v1.2.3 [30b576b](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/30b576b2933d9645141d253a4f5504a959c6e9a5)

---

## v1.2.2

### What's Changed

* chore(changelog): update CHANGELOG and README.md [9d26c11](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/9d26c11943e833f2959024e8a54ec2c26e6d9cf8)
* feat(events): add the bottom-G reply [85ab90b](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/85ab90ba9d3172ed3814afe1f8eb25014095440e)
* chore: update off.sh and on.sh [94faef1](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/94faef162609536be43475f5c0efb88e3f6c891e)
* feat: add starter scripts [23c0a10](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/23c0a10b44a94b8f05af4d1844bd719b8c7b72b9)
* docs(readme): update README.md with badges [c8755df](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/c8755df2310524fde51dc555bfc8c499b3fb902a)

---

## v1.2.1

### What's Changed

* chore(release): update 5 files for v1.2.1 [36a3e6a](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/36a3e6aed28e2cf8548ca5f671ed67037cfa3d70)

---

## v1.2.0

### What's Changed

* chore(release): update 10 files for v1.2.0 [dc1e725](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/dc1e725acf8ab3ded9146b0414d5bffbef7e96f1)

---

## v1.1.0

### What's Changed

* feat: add emojis [7347654](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/734765457130c4588fcfb27b35d5860a60a6b6ce)
* fix: update bot.py [f9a319f](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f9a319fa4d011ac3a66fd2c1ce8dd84418340f82)
* fix: update bot.py [a07834a](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a07834a7a3fc20a3d0ca303f24f8c31121b7442e)
* fix: update bot.py [29a15f9](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/29a15f94589262277726050aa7831c9625479171)
* feat(weather): add `/weather <location>` [cae2dd7](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/cae2dd72da09d19faf62350e5c07eedf0d4c5c33)
* docs(changelog): update CHANGELOG [70fc7f3](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/70fc7f376995762fbfd117703dc3c78ac2616407)
* docs(changelog): add CHANGELOG [0fe3ae7](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/0fe3ae7c9970c93048d3f61a18009d5654919db9)
* docs(readme): update README.md [bbeec99](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/bbeec996037d8f6acc9858eb9d1b5886cb69fecf)
* feat(time): add `/time <location>` feature [f8cb13f](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/f8cb13f9703fc2f81c0451206d794d00a87f3997)
* docs(license): add LICENSE [53ad494](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/53ad4944b73f758f63009e4866ea7e6f440f69f2)
* ci: update .gitlab-ci.yml [3d7dbdd](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/3d7dbdd9dcbe4db54007dd6b48d763928e21ef12)
* ci: update .gitlab-ci.yml [6853b6e](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/6853b6e9a5a47391b4f0c1ec58dd528b6c3eb5d2)
* ci: update .gitlab-ci.yml [037bde4](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/037bde44abfaf990710f187a7ab2ceca96c3bc28)
* ci: update .gitlab-ci.yml [a0dcfe6](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a0dcfe6c0cabe6411b24de2ccf3a71211aa8463a)
* ci: add .gitlab-ci.yml [a5b033e](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/a5b033e158436916aca5824a0131884c7149e980)
* chore: remove IDE .idea directory [2483c64](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/2483c645dc9df95d9783bb6bff6b4675d1f324f6)
* docs(readme): add installation and usage instructions [4277975](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/427797585eb354047fd80f955e26007a14f13bf2)

---

## v1.0.0

### What's Changed

* docs(readme): update README.md [6a37baa](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/6a37baa77c091801261a1e60d7ad8e0a004585ee)
* feat(translate): make `/translate` work [afd1d21](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/afd1d211231cbe048bbd511a4724f8ceb6f6ff5d)
* chore: initial commit [5e52b6d](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/5e52b6dacaecdb5d76c8474eb84691a8074e6868)
