{
  pkgs,
  osConfig,
  lib,
  ...
}: let
  inherit (lib.modules) mkIf;

  cfg = osConfig.garden.presets.gui;

  mkScript = name: script: pkgs.writeShellScriptBin name (builtins.readFile script);

  scripts = builtins.mapAttrs mkScript {
    changevolume = ./changevolume;
    confirm = ./confirm;
    fopen = ./fopen;
    git-dl = ./git-dl;
    imgv = ./imgv;
    kitty-scrollback = ./kitty-scrollback;
    launcher = ./launcher;
    man-zathura = ./man-zathura;
    ocr = ./ocr;
    organize-downloads = ./organize-downloads;
    powermenu = ./powermenu;
    quicklinks = ./quicklinks;
    repoctl = ./repoctl;
    rofi-bluetooth = ./rofi-bluetooth;
    rofi-gridview = ./rofi-gridview;
    rofi-translate = ./rofi-translate;
    s-img = ./s-img;
    selectwall = ./selectwall;
    yazi-dir = ./yazi-dir;
  };
in {
  config = mkIf cfg.enable {
    home.packages = builtins.attrValues scripts ++ [(pkgs.callPackage ../../../../apps/ocr-lookup {})];
  };
}
