# Contributing to Sakinah

We welcome bug reports, Arabic copy edits, accessibility improvements and reproducible timetable comparisons. Check [open issues](https://github.com/ttigero/Sakinah-Prayer-Times-Adhan/issues) first. Send security reports [privately](SECURITY.md).

## Reproduce a problem

Include the Sakinah version, distribution, desktop session, expected result and steps to reproduce. For timing questions use a public city, date, IANA time zone, calculation profile, Asr rule, offsets and a link to the timetable. Remove coordinates, private settings and notification history from reports and images.

## Propose a change

1. Create a branch from `main`. Follow the [development guide](docs/development.md) and use a disposable profile.
2. Keep changes focused. Add a regression test, run the relevant suites and describe the results in the pull request. For UI work check both themes, Arabic shaping and right-to-left placement. For data changes document input versions, licenses, transformations and hashes.
3. Update both READMEs for visible changes. Run `git diff --check` and inspect the staged files. Leave local settings, credentials, build output and recordings out of pull requests.

Submit original contributions under [GPL-3.0-only](LICENSE). Keep third-party notices intact. Supply provenance and explicit redistribution terms for any proposed external resource. See [the inventory](THIRD_PARTY_NOTICES.md).
