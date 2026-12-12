import 'uikit-lit/styles/fleet-base';
import 'uikit-lit/styles/fleet-list';
import 'uikit-lit/styles/fleet-prose';
import 'uikit-lit/styles/fleet-toolbar';
import 'uikit-lit/styles/fleet-workspace';
import 'uikit-lit/styles/fleet-dialog';
import '../node_modules/uikit-lit/dist/foundation/system-fonts.js';
import '../node_modules/uikit-lit/dist/components/templates/window.js';
import '../node_modules/uikit-lit/dist/components/atoms/button.js';
import '../node_modules/uikit-lit/dist/components/atoms/image-view.js';
import '../node_modules/uikit-lit/dist/components/organisms/navigation-bar.js';
import '../node_modules/uikit-lit/dist/components/atoms/segmented-control.js';
import '../node_modules/uikit-lit/dist/components/atoms/search-text-field.js';
import '../node_modules/uikit-lit/dist/components/molecules/content-unavailable-view.js';
import '../node_modules/uikit-lit/dist/components/atoms/icon-tile.js';
import { registerFleetSymbols } from 'uikit-lit/foundation';
import { UIImage } from '../node_modules/uikit-lit/dist/foundation/image.js';

// SF Symbols the approved card uses that the kit's open set does not bundle: the shared Fleet fallbacks (bookmark, the
// graph's point.3.connected.trianglepath.dotted), then the app's own. The note tiles take the card's hierarchical
// glyphs from Phosphor's duotone set (an outline over a pale fill): the filled card (#launch), the quote (#research) and,
// for a note titled with a date (story 001), a calendar drawn the same way. The layered squares (#design) are the Kit's
// square.3.layers.3d.top.filled.
registerFleetSymbols();
const files = import.meta.glob('../node_modules/@phosphor-icons/core/assets/{regular/arrow-bend-down-right,fill/book-fill,duotone/credit-card-duotone,duotone/quotes-duotone,duotone/calendar-blank-duotone}.svg', {
  eager: true, query: '?raw', import: 'default',
});
const icons = {
  'arrow.turn.down.right': 'regular/arrow-bend-down-right',
  'book.closed.fill': 'fill/book-fill',
  'note.card': 'duotone/credit-card-duotone',
  'note.quote': 'duotone/quotes-duotone',
  'note.daily': 'duotone/calendar-blank-duotone',
};
UIImage.registerBundledSvgSymbols(Object.fromEntries(
  Object.entries(icons).map(([name, file]) => [name, files['../node_modules/@phosphor-icons/core/assets/' + file + '.svg']]),
));
