import '../node_modules/uikit-lit/dist/foundation/system-fonts.js';
import '../node_modules/uikit-lit/dist/components/templates/window.js';
import '../node_modules/uikit-lit/dist/components/atoms/button.js';
import '../node_modules/uikit-lit/dist/components/atoms/image-view.js';
import { UIImage } from '../node_modules/uikit-lit/dist/foundation/image.js';

const files = import.meta.glob('../node_modules/@phosphor-icons/core/assets/{regular/{arrow-bend-down-right,arrow-circle-right,book,bookmark-simple,calendar,caret-left,caret-right,caret-up-down,dots-three,dots-three-circle,file-text,graph,hash,link-simple,magnifying-glass,note-pencil,sidebar},fill/bookmark-simple-fill}.svg', {
  eager: true, query: '?raw', import: 'default',
});
const icons = {
  'arrow.right.circle': 'regular/arrow-circle-right',
  'arrow_turn_down_right': 'regular/arrow-bend-down-right',
  'book_closed_fill': 'regular/book',
  'bookmark': 'regular/bookmark-simple',
  'bookmark_fill': 'fill/bookmark-simple-fill',
  'calendar': 'regular/calendar',
  'chevron.left': 'regular/caret-left',
  'chevron.right': 'regular/caret-right',
  'chevron.up.chevron.down': 'regular/caret-up-down',
  'doc_text': 'regular/file-text',
  'ellipsis': 'regular/dots-three',
  'ellipsis.circle': 'regular/dots-three-circle',
  'link': 'regular/link-simple',
  'magnifyingglass': 'regular/magnifying-glass',
  'number': 'regular/hash',
  'point_3_connected_trianglepath_dotted': 'regular/graph',
  'sidebar.left': 'regular/sidebar',
  'square.and.pencil': 'regular/note-pencil',
};
UIImage.registerSymbols(Object.fromEntries(Object.entries(icons).map(([name, file]) => {
  const source = files['../node_modules/@phosphor-icons/core/assets/' + file + '.svg'];
  const svg = new DOMParser().parseFromString(source, 'image/svg+xml').documentElement;
  return [name, { viewBox: svg.getAttribute('viewBox'), svg: '<g fill="currentColor">' + svg.innerHTML + '</g>' }];
})));
