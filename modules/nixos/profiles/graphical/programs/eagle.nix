{
  pkgs,
  inputs,
  ...
}: {
  environment.systemPackages = [
    inputs.eagle.packages.${pkgs.system}.default
  ];

  # Required for Machine ID hardware licensing verification
  services.udev.packages = [
    inputs.eagle.packages.${pkgs.system}.default
  ];
}
