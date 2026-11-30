{
  lib,
  pkgs,
  osConfig,
  ...
}: let
  inherit (lib.modules) mkIf;

  cfg = osConfig.garden.programs.fileManager;
in {
  programs.yazi = mkIf cfg.yazi.enable {
    enable = true;
    shellWrapperName = "yy";
    #package = inputs.yazi.packages.${pkgs.stdenv.hostPlatform.system}.yazi;

    settings = {
      opener = {
        edit = [
          {
            run = "nvim %s";
            desc = "$EDITOR";
            block = true;
            for = "unix";
          }
        ];
        open = [
          {
            run = "xdg-open %s1";
            desc = "Open";
            for = "linux";
          }
        ];
        reveal = [
          {
            run = "xdg-open %d1";
            desc = "Reveal";
            for = "linux";
          }
          {
            run = "exiftool %s1; echo \"Press enter to exit\"; read _";
            block = true;
            desc = "Show EXIF";
            for = "unix";
          }
        ];
        extract = [
          {
            run = "ya pub extract --list %s";
            desc = "Extract here";
            for = "unix";
          }
        ];
        play = [
          {
            run = "mpv --force-window %s";
            orphan = true;
            for = "unix";
          }
          {
            run = "mediainfo %s1; echo \"Press enter to exit\"; read _";
            block = true;
            desc = "Show media info";
            for = "unix";
          }
        ];
        set_wallpaper = [
          {
            run = "selectwallpaper --path %s1";
            desc = "Set as wallpaper";
            for = "linux";
          }
        ];
        ripdrag = [
          {
            run = "${pkgs.ripdrag}/bin/ripdrag -s 100 -H 100 %s1";
            desc = "Drag and drop";
            for = "linux";
          }
        ];
      };

      open = {
        rules = [
          {
            url = "*/";
            use = [
              "edit"
              "open"
              "reveal"
              "ripdrag"
            ];
          }
          {
            mime = "text/*";
            use = [
              "edit"
              "open"
              "reveal"
              "ripdrag"
            ];
          }
          {
            mime = "image/*";
            use = [
              "open"
              "set_wallpaper"
              "reveal"
              "ripdrag"
            ];
          }
          {
            mime = "{audio,video}/*";
            use = [
              "play"
              "reveal"
              "ripdrag"
            ];
          }
          {
            mime = "application/{,g}zip";
            use = [
              "extract"
              "reveal"
              "ripdrag"
            ];
          }
          {
            mime = "application/x-{tar,bzip*,7z-compressed,xz,rar}";
            use = [
              "extract"
              "reveal"
              "ripdrag"
            ];
          }
          {
            mime = "application/{json,ndjson,x-ndjson}";
            use = [
              "edit"
              "reveal"
              "ripdrag"
            ];
          }
          {
            mime = "*/javascript";
            use = [
              "edit"
              "reveal"
              "ripdrag"
            ];
          }
          {
            mime = "inode/empty";
            use = [
              "edit"
              "reveal"
              "ripdrag"
            ];
          }
          {
            url = "*";
            use = [
              "open"
              "edit"
              "reveal"
              "ripdrag"
            ];
          }
        ];
      };
    };
  };
}
