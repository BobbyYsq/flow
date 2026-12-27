/* Every kind of file flow knows, by the ending of its name: the one table, for the page (kinds.js) and for the programs
   (scripts/documents.py). A new ending: here, nowhere else. A new "draw" also needs its drawing in viewer.js (DRAW: it only hands over what it drew, its pages one by one as {cls, names, drawOne} when they are
   shown one at a time, as table does; draw() there puts them on the board, cleaned, and nothing else may; html found in the file becomes an element only by el() there) and
   its name for him in kinds.js (KIND_NAME); a new "attach" its name in kinds.js (KINDS) and in ais.json (reads).
     draw    how the viewer shows it; "": it cannot, he can only keep it
     attach  what it is when he sends it to an AI (ais.json, reads: which AI takes which); "": it cannot be sent
     doc     what it is among his documents: "words" (shown from its own text), "read" (read as words, in a format of its own),
             "other" (tables, slides): these three are listed wherever they lie in the project; "media" (pictures, sound,
             video): only among what an AI made for him and what is for others; "": not a document of his (mostly code)
     mime    pictures only: what a browser calls it
   Programs read the list below as JSON: only JSON after the "=". */
export const FILE_KINDS =
[
  {"draw": "image", "attach": "image", "doc": "media", "ext": "png", "mime": "image/png"},
  {"draw": "image", "attach": "image", "doc": "media", "ext": "jpg jpeg", "mime": "image/jpeg"},
  {"draw": "image", "attach": "image", "doc": "media", "ext": "gif", "mime": "image/gif"},
  {"draw": "image", "attach": "image", "doc": "media", "ext": "webp", "mime": "image/webp"},
  {"draw": "image", "attach": "text", "doc": "media", "ext": "svg", "mime": "image/svg+xml"},
  {"draw": "image", "attach": "heic", "doc": "media", "ext": "heic", "mime": "image/heic"},
  {"draw": "image", "attach": "heic", "doc": "media", "ext": "heif", "mime": "image/heif"},
  {"draw": "image", "attach": "", "doc": "media", "ext": "avif", "mime": "image/avif"},
  {"draw": "pdf", "attach": "pdf", "doc": "read", "ext": "pdf"},
  {"draw": "table", "attach": "text", "doc": "other", "ext": "csv tsv"},
  {"draw": "table", "attach": "", "doc": "other", "ext": "xlsx xlsm xls ods numbers"},
  {"draw": "word", "attach": "", "doc": "read", "ext": "docx"},
  {"draw": "", "attach": "", "doc": "other", "ext": "doc ppt pptx"},
  {"draw": "page", "attach": "text", "doc": "words", "ext": "html htm"},
  {"draw": "md", "attach": "text", "doc": "words", "ext": "md markdown"},
  {"draw": "plain", "attach": "text", "doc": "words", "ext": "txt"},
  {"draw": "plain", "attach": "text", "doc": "", "ext": "json jsonl py js mjs cjs ts tsx jsx css scss less yaml yml toml xml sh zsh bash fish log ini cfg conf env sql rb go rs java kt kts swift c h cc cpp hpp cs php lua r pl dart vue graphql proto gradle"},
  {"draw": "audio", "attach": "sound", "doc": "media", "ext": "mp3 m4a wav aac ogg flac"},
  {"draw": "", "attach": "sound", "doc": "", "ext": "opus aif aiff caf amr"},
  {"draw": "video", "attach": "video", "doc": "media", "ext": "mp4 mov m4v webm"},
  {"draw": "", "attach": "video", "doc": "", "ext": "avi mkv 3gp"},
  {"draw": "", "attach": "archive", "doc": "", "ext": "zip rar 7z tar gz tgz bz2 xz"}
]
