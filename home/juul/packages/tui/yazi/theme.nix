{pkgs, ...}: {
  programs.yazi = {
    flavors = {
      inherit (pkgs.yaziPlugins) kanagawa;

      gruvbox-material = pkgs.fetchFromGitHub {
        owner = "matt-dong-123";
        repo = "gruvbox-material.yazi";
        rev = "e0fd2d800aeb6adb680496b1a5ef125b901b7413";
        hash = "sha256-mfIdFIe++jRDbTQBcLlpAq91JzmgL2SvqPxkYuCnKdQ=";
      };
    };

    theme = {
      flavor = {
        dark = "gruvbox-material";
      };
    };
  };
}
