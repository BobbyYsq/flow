elk.bundled.js: elkjs 0.9.3 (Eclipse Layout Kernel), unmodified, from npm. License: EPL-2.0, see elk-LICENSE.md. Used by the board to lay out the module map.
idiomorph.min.js: idiomorph 0.8.0 (github.com/bigskysoftware/idiomorph), unmodified, from npm. License: 0BSD, see idiomorph-LICENSE.md. Used by the board so a redraw changes only what differs: scroll positions, what he is typing and open sections stay as they are.
pdf.min.mjs, pdf.worker.min.mjs: pdf.js 6.5.438 (pdfjs-dist, legacy build, for older Safari), unmodified, from npm. License: Apache-2.0, see pdfjs-LICENSE.txt. Used by the viewer to draw a PDF page by page.
xlsx.full.min.js: SheetJS Community Edition 0.20.3, unmodified, from cdn.sheetjs.com. License: Apache-2.0, see xlsx-LICENSE.txt. Used by the viewer to draw a spreadsheet or CSV as a table.
jszip.min.js: JSZip 3.10.2, unmodified, from npm. License: MIT (dual MIT or GPLv3; used under MIT), see jszip-LICENSE.md. Needed by docx-preview to open a .docx.
docx-preview.min.js: docx-preview 0.4.1, unmodified, from npm. License: Apache-2.0, see docx-preview-LICENSE.txt. Used by the viewer to draw a Word document as Word lays it out.
qrcode.mjs: qrcode-generator 2.0.4, unmodified, from npm. License: MIT, see qrcode-LICENSE.txt. Used by 「在手机上用」 to draw the two codes his phone scans.

Put in a newer one: replace the file under the same name, change its line above (version, where from) and its mark below, and look at what it draws once on the board. Nothing else names the version: the page asks for each file with the time it was last changed in its address (libs() in plugin/board/server.py), so a phone that kept the old one fetches the new. The two pdf.js files are always of the same version.

As they came: each file, the start of its SHA-256, and where it was fetched. The programs were compared byte by byte with these on 2026-12-22; one that differs was edited here, which is never done. To check again: fetch it and `cmp`:

docx-preview-LICENSE.txt 0ed0b35bd10cb0d9
docx-preview.min.js c4a133c65a112799 https://unpkg.com/docx-preview@0.4.1/dist/docx-preview.min.js
elk-LICENSE.md 89591d4578fb1ebd
elk.bundled.js b0745abd7f23cd91 https://unpkg.com/elkjs@0.9.3/lib/elk.bundled.js
idiomorph-LICENSE.md d3d2456f76414f24
idiomorph.min.js 4cbd535caf7663a5 https://unpkg.com/idiomorph@0.8.0/dist/idiomorph.min.js
jszip-LICENSE.md 566c953c6090b121
jszip.min.js 7f839b2d4688b845 https://unpkg.com/jszip@3.10.2/dist/jszip.min.js
pdf.min.mjs 522ad2c83bc8a001 https://unpkg.com/pdfjs-dist@6.5.438/legacy/build/pdf.min.mjs
pdf.worker.min.mjs b4c8353ded0d88d2 https://unpkg.com/pdfjs-dist@6.5.438/legacy/build/pdf.worker.min.mjs
pdfjs-LICENSE.txt 0d542e0c8804e39a
qrcode-LICENSE.txt 3a850fa5f08101db
qrcode.mjs ea91d7118a539528 https://unpkg.com/qrcode-generator@2.0.4/dist/qrcode.mjs
xlsx-LICENSE.txt 4d2a38ac35cda06a
xlsx.full.min.js cc015130aa8521e7 https://cdn.sheetjs.com/xlsx-0.20.3/package/dist/xlsx.full.min.js
