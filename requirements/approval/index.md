# Approved NeoCloud visual baseline

The product owner approved the iPhone and iPad review on 3 December 2026. Start the port from the [product requirements](../index.md) and compare the result with the [iPhone baseline](iphone.png) and [iPad baseline](ipad.png). The original [versioned approval packet](https://github.com/flying-dice/neocloud-apps/blob/bfb6c0c06ed44d9dfe0c6b226ed6769508f802b2/design/2026-12-03-migration-review/README.md) records the approval across all applications.

## Original implementation comparison

- [iPhone web capture](actual/iphone.png) and [pixel difference](actual/iphone-diff.png) at 402 × 874 CSS pixels, DPR 3.
- [iPad web capture](actual/ipad.png) and [pixel difference](actual/ipad-diff.png) at 1032 × 1376 CSS pixels, DPR 2.

Framework7 provides the panel, navigation bar, lists, searchbar, segmented controls, checkbox, dialogs, popup and toast. The desktop note pane sits beside the list in the approved three-column arrangement; the compact reader and list share one pane. Browser capture omits the iOS status bar, uses the scratch node's current fixture timestamps, and shows the Markdown links inline as well as their related-note entries.

- [Framework7 Panel](https://framework7.io/docs/panel)
- [Framework7 List](https://framework7.io/docs/list-view)
- [Framework7 Searchbar](https://framework7.io/docs/searchbar)

[Notebook Graph on iPad](actual/ipad-graph.png) records the browser verification of the network view. Four notes produce three unique links, and clicking a note dot opens its note. The approved review packet included the reading view.

## Fleet UIKit

**Independent UX approval pending** for the responsive Fleet build. Revision `710eb5b983e08549` is available on [vos-dev](https://vos-dev.beluga-sirius.ts.net:8443/apps/notebooks/). The [deployment](https://gitlab.beluga-sirius.ts.net/flying-dice/vos-dev-ansible/-/pipelines/22696) and browser checks provide evidence for the reviewer. Record the independent review decision and any findings against the revision on [NEOC-591](https://flying-dice.atlassian.net/browse/NEOC-591). See the [migration criteria](../index.md#fleet-uikit-migration) for the responsive panes and packaged assets.

The comparison fixture includes explicit wiki links and tags in the Markdown. The browser presents that content in the note as well as the related-note cards and tag chips.
