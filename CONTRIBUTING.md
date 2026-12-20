# Contributing

A useful issue includes your OS, filesystem if known, Python and Git versions,
a minimal list of invented filenames, what CheckoutLint reported, and what
happened on disk. Remove private project names and local paths.

For a new rule, add a failing example and a similar safe example to tests/.
Use in-memory paths for names that are illegal on some platforms. Run
`python -m unittest discover -s tests -v` and update the rule table.

Maintainers should reproduce reports, discuss false positives, review changes,
and record tested platforms and behavior changes in each release. Useful
areas for contributions include real filesystem comparisons and support
for SARIF reports.
