{osConfig, ...}: let
  inherit (osConfig.garden.environment) flakePath;
in {
  programs.yazi.keymap = {
    mgr.prepend_keymap = [
      {
        on = ["<C-s>"];
        run = "shell --interactive -- yazi-dir";
        desc = "Preview all images in the current directory with rofi";
      }
      {
        on = ["I"];
        run = "shell --interactive -- imgv";
        desc = "Preview all images in the current directory with vimiv";
        # run = "shell --interactive -- pqiv --auto-montage-mode .";
        # desc = "Preview all images in the current directory with pqiv";
        # run = "shell --interactive -- swayimg --gallery .";
        # desc = "Preview all images in the current directory with swayimg";
      }
      {
        on = ["T"];
        run = "shell --interactive -- rofi-gridview";
        desc = "Preview all images in the current directory with rofi";
      }
      {
        on = ["g" "h"];
        run = "cd ~";
        desc = "Go to the home directory";
      }
      {
        on = ["g" "n"];
        run = "cd ${flakePath}";
        desc = "Go to the nixos config directory";
      }
      {
        on = ["g" "c"];
        run = "cd ~/.config";
        desc = "Go to the config directory";
      }
      {
        on = ["g" "d"];
        run = "cd ~/documents";
        desc = "Go to the documents directory";
      }
      {
        on = ["g" "D"];
        run = "cd ~/downloads";
        desc = "Go to the downloads directory";
      }
      {
        on = ["g" "p"];
        run = "cd ~/media/pictures";
        desc = "Go to the pictures directory";
      }
      {
        on = ["g" "v"];
        run = "cd ~/media/videos";
        desc = "Go to the videos directory";
      }
      {
        on = ["g" "w"];
        run = "cd ~/media/pictures/wallpapers";
        desc = "Go to the wallpapers directory";
      }
      {
        on = ["g" "t"];
        run = "cd /tmp";
        desc = "Go to the temporary directory";
      }
      {
        on = ["g" "<Space>"];
        run = "cd --interactive";
        desc = "Go to a directory interactively";
      }
      {
        on = ["z"];
        run = "plugin zoxide";
        desc = "Jump to a directory via zoxide";
      }
      {
        on = ["Z"];
        run = "plugin fzf";
        desc = "Jump to a file/directory via fzf";
      }
    ];
  };
}
