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
// graph's point.3.connected.trianglepath.dotted), then the app's own.
registerFleetSymbols();
const files = import.meta.glob('../node_modules/@phosphor-icons/core/assets/{regular/arrow-bend-down-right,fill/book-fill}.svg', {
  eager: true, query: '?raw', import: 'default',
});
const icons = {
  'arrow.turn.down.right': 'regular/arrow-bend-down-right',
  'book.closed.fill': 'fill/book-fill',
};
UIImage.registerBundledSvgSymbols(Object.fromEntries(
  Object.entries(icons).map(([name, file]) => [name, files['../node_modules/@phosphor-icons/core/assets/' + file + '.svg']]),
));
