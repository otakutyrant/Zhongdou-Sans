/**
  Pin interpreters, renderers, fonts, and standalone development tools.
*/
{
  description = "Reproducible development tools for Zhongdou Sans";

  inputs = {
    # DECLARATION: Match the stable dotfiles pin for reproducible specimens.
    # Pin directly because dotfiles already depends on this flake.
    nixpkgs.url = "github:NixOS/nixpkgs/cd4ea8d57de16f4810bc5f14207bac45fbf19f67";

    nixpkgs-unstable.url = "github:NixOS/nixpkgs/02c087f3fe673c9e317f206a627cb6b910336dbe";
  };

  outputs =
    {
      self,
      nixpkgs,
      nixpkgs-unstable,
      ...
    }:
    let
      forAllSystems = nixpkgs.lib.genAttrs [
        "x86_64-linux"
        "aarch64-linux"
      ];
    in
    {
      packages = forAllSystems (
        system:
        let
          pkgs = import nixpkgs { inherit system; };
        in
        {
          default = pkgs.callPackage ./package.nix { source = self; };
        }
      );

      formatter = forAllSystems (system: nixpkgs.legacyPackages.${system}.nixfmt-tree);

      devShells = forAllSystems (
        system:
        let
          pkgs = import nixpkgs { inherit system; };
          python = pkgs.python314;

          # KNOWLEDGE: hb-view ships in the Cairo-enabled development output.
          harfbuzzView = (pkgs.harfbuzz.override { withCairo = true; }).dev;

          # KNOWLEDGE: The Nur release bundles its own Nushell runtime.
          nurVersion = "0.30.2+0.115.1";
          nurRelease =
            {
              x86_64-linux = {
                target = "x86_64-unknown-linux-gnu";
                hash = "sha256-z3tGydpAvg5uinfmZYH/fr6uB+nok2ajVK77C/tgDV4=";
              };
              aarch64-linux = {
                target = "aarch64-unknown-linux-gnu";
                hash = "sha256-hFOd+XN5/gPvZ0F7CPnAQlyBK1f3rB+Gge2ePjgTPk4=";
              };
            }
            .${system};
          nur = pkgs.stdenvNoCC.mkDerivation {
            pname = "nur";
            version = nurVersion;
            src = pkgs.fetchurl {
              url = "https://github.com/nur-taskrunner/nur/releases/download/v${nurVersion}/nur-${nurVersion}-${nurRelease.target}.tar.gz";
              inherit (nurRelease) hash;
            };
            sourceRoot = "nur-${nurVersion}-${nurRelease.target}";
            nativeBuildInputs = [ pkgs.autoPatchelfHook ];
            buildInputs = [ pkgs.stdenv.cc.cc.lib ];
            # no-bash-allow: Nix stdenv requires this binary installation phase.
            installPhase = ''
              runHook preInstall
              install -Dm755 nur $out/bin/nur
              runHook postInstall
            '';
          };
        in
        {
          default = pkgs.mkShell {
            packages = [
              pkgs.biome
              pkgs.chromium
              pkgs.fontconfig
              pkgs.git
              pkgs.openssh
              pkgs.gh
              pkgs.harfbuzz
              harfbuzzView
              pkgs.nixfmt-tree
              nixpkgs-unstable.legacyPackages.${system}.nushell
              pkgs.uv
              pkgs.osv-scanner
              pkgs.oxipng
              pkgs.prettier
              nixpkgs-unstable.legacyPackages.${system}.process-compose
              pkgs.sarasa-gothic
              nixpkgs-unstable.legacyPackages.${system}.nu-lint
              nur
              python
            ];

            UV_PYTHON_DOWNLOADS = "never";

            # KNOWLEDGE: Hosted Ubuntu restricts user namespaces. The profile must
            # match the browser executable inside the wrapper.
            CHROMIUM_APPARMOR_PROFILE = pkgs.writeText "zhongdou-chromium.apparmor" ''
              abi <abi/4.0>,
              include <tunables/global>

              profile zhongdou-chromium "${pkgs.chromium.browser}/libexec/chromium/chromium" flags=(unconfined) {
                userns,
              }
            '';

            # KNOWLEDGE: makeFontsConf includes host rules and XDG fonts that can change specimens.
            FONTCONFIG_FILE = pkgs.writeText "zhongdou-fonts.conf" ''
              <?xml version="1.0"?>
              <!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
              <fontconfig>
                <dir>${pkgs.source-han-sans}/share/fonts</dir>
                <dir>${pkgs.dejavu_fonts}/share/fonts</dir>
                <cachedir prefix="xdg">fontconfig</cachedir>
                <include>${pkgs.fontconfig.out}/etc/fonts/conf.d/10-hinting-slight.conf</include>
                <include>${pkgs.fontconfig.out}/etc/fonts/conf.d/10-sub-pixel-none.conf</include>
                <include>${pkgs.fontconfig.out}/etc/fonts/conf.d/10-yes-antialias.conf</include>
                <include>${pkgs.fontconfig.out}/etc/fonts/conf.d/11-lcdfilter-default.conf</include>
                <alias binding="strong">
                  <family>sans-serif</family>
                  <prefer><family>Source Han Sans SC</family></prefer>
                </alias>
                <alias binding="strong">
                  <family>serif</family>
                  <prefer><family>DejaVu Serif</family></prefer>
                </alias>
                <alias binding="strong">
                  <family>monospace</family>
                  <prefer><family>DejaVu Sans Mono</family></prefer>
                </alias>
              </fontconfig>
            '';

            SARASA_REGULAR_TTC = "${pkgs.sarasa-gothic}/share/fonts/truetype/Sarasa-Regular.ttc";

            # no-bash-allow: nix develop evaluates shellHook through its required shell interface.
            shellHook = ''
              # KNOWLEDGE: Shell greetings on stdout corrupt machine-readable Nur output.
              echo "Zhongdou Sans dev shell ready: use 'nur --help' to list project tasks." >&2
            '';
          };
        }
      );
    };
}
