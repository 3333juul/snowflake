{
  lib,
  writeShellScriptBin,
  runCommand,
  python3,
  tesseract,
  gtk4,
  glib,
  gdk-pixbuf,
  pango,
  harfbuzz,
  graphene,
  gobject-introspection,
  grim,
  sdcv,
  wl-clipboard,
}: let
  python = python3.withPackages (ps: [ps.pillow ps.pygobject3]);
  typelibs = lib.makeSearchPathOutput "out" "lib/girepository-1.0" [
    gtk4
    glib
    gdk-pixbuf
    pango
    harfbuzz
    graphene
    gobject-introspection
  ];
  runtimePath = lib.makeBinPath [grim sdcv wl-clipboard];
  tessdata = runCommand "ocr-lookup-eng-tessdata" {} ''
    mkdir -p "$out"
    ln -s ${tesseract.languages.eng} "$out/eng.traineddata"
  '';
in
  writeShellScriptBin "ocr-lookup" ''
    if [ "$#" -eq 0 ] && [ -z "''${XDG_ACTIVATION_TOKEN-}''${DESKTOP_STARTUP_ID-}" ]; then
      if ${lib.getExe' glib "gdbus"} call --session --timeout 1 \
        --dest io.github.juul.OcrLookup --object-path /io/github/juul/OcrLookup \
        --method org.freedesktop.Application.Activate '{}' >/dev/null 2>&1; then
        exit 0
      fi
    fi

    export PATH="${runtimePath}:$PATH"
    export GI_TYPELIB_PATH="${typelibs}''${GI_TYPELIB_PATH:+:$GI_TYPELIB_PATH}"
    export OCR_LOOKUP_LIBTESSERACT="${tesseract.tesseractBase}/lib/libtesseract.so"
    export OCR_LOOKUP_TESSDATA="${tessdata}"
    exec ${python}/bin/python3 ${./.}/main.py "$@"
  ''
