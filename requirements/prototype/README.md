# Notebooks design preview

From the repository root, run `npm ci --ignore-scripts` and `npm run preview:design`. Open the printed URL to see Launch plan. Use the browser’s responsive tools to check desktop at 1000 × 660, the Library overlay on tablet at 834 × 1194, and the navigation stack on phone at 393 × 852. Remove the note query from the preview URL to start at the Library on phone. At 852 × 393, phone landscape shows the notes and reader side by side. The preview starts with sample notes and keeps edits in memory until it exits.

The SwiftUI prototype and approved screenshots set the layout. Large tablets in portrait use the approved iPad pane widths. The desktop preview uses the original Swift desktop proportions. To load the four notes from the approved iPhone and iPad captures, run `python requirements/prototype/preview.py --fixture studio` after building. The browser preview serves the same Vite build as NeoCloud, so the navigation bars, icon buttons, search field, and segmented control come from the same Fleet UI Kit components in both places.

Notebooks pins the shared Fleet UI Kit to an immutable GitHub revision and imports the published workspace, list and dialog styles.
