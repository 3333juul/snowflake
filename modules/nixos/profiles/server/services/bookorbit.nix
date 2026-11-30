{pkgs, ...}: {
  services.bookorbit = {
    enable = false; # Requires PostgreSQL >= 16 and the environmentFile below.
    package = pkgs.bookorbit;

    user = "bookorbit";
    group = "bookorbit";
    openFirewall = false;

    environmentFile = "/var/lib/bookorbit.env";
    createDatabaseLocally = true;

    environment = {
      HOST = "127.0.0.1";
      PORT = 3000;
      APP_URL = "http://localhost:3000";
      DATABASE_URL = "postgresql:///bookorbit?host=/run/postgresql&user=bookorbit";
      APP_DATA_PATH = "/var/lib/bookorbit";
    };
  };
}
