/**
  Pin interpreters, renderers, fonts, and standalone development tools.
*/
{
  description = "Reproducible development tools for Zhongdou Sans";

  inputs = {
    # Pin nixpkgs so Chromium, fontTools, fonts, and the PNG encoder stay stable.
    # Match dotfiles/flake.lock nixpkgs so identical packages share
    # store paths. Keep this revision aligned when updating dotfiles. A direct
    # pin avoids a dependency cycle with dotfiles, which consumes this flake.
    nixpkgs.url = "github:NixOS/nixpkgs/cd4ea8d57de16f4810bc5f14207bac45fbf19f67";

    # Share dotfiles' newer watcher and packaged Nushell linter.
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
      # Chromium supplies this headless rendering workflow on NixOS/Linux.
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
          # Reuse the nixpkgs-ready expression while building the current
          # working tree instead of downloading the latest formal release.
          default = pkgs.callPackage ./package.nix { source = self; };
        }
      );

      # nixfmt-tree applies the official Nix style to every Nix file and also
      # provides a non-mutating CI mode used by the Nur command catalog.
      formatter = forAllSystems (system: nixpkgs.legacyPackages.${system}.nixfmt-tree);

      devShells = forAllSystems (
        system:
        let
          pkgs = import nixpkgs { inherit system; };
          python = pkgs.python314;

          # Cairo support makes hb-view available alongside hb-shape, allowing
          # focused PNG specimens of the exact glyph sequence HarfBuzz shapes.
          harfbuzzView = (pkgs.harfbuzz.override { withCairo = true; }).dev;

          # Nur bundles a matching Nushell runtime. Pin its official binary so
          # contributors do not need the task runner in their global profile.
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
              # Biome checks the framework-free JavaScript and CSS without
              # introducing a separate Node package graph.
              pkgs.biome
              pkgs.chromium
              pkgs.fontconfig
              pkgs.git
              pkgs.openssh
              # GitHub CLI publishes release artifacts from the validated tag.
              pkgs.gh
              # The standard output supplies hb-shape. The Cairo-enabled
              # development output additionally supplies hb-view.
              pkgs.harfbuzz
              harfbuzzView
              pkgs.nixfmt-tree
              nixpkgs-unstable.legacyPackages.${system}.nushell
              pkgs.uv
              pkgs.osv-scanner
              pkgs.oxipng
              pkgs.prettier
              # Process Compose hosts each worktree's headless Panoptor
              # session; Nur remains the public task and control interface.
              nixpkgs-unstable.legacyPackages.${system}.process-compose
              # The public site embeds only the glyphs used by its inscription
              # and prose, but the build starts from the official SC face.
              pkgs.sarasa-gothic
              nixpkgs-unstable.legacyPackages.${system}.nu-lint
              nur
              python
            ];

            UV_PYTHON_DOWNLOADS = "never";

            # Hosted Ubuntu restricts user namespaces for binaries that lack an
            # AppArmor profile. Attach only to the immutable browser executable
            # used by the pinned wrapper, with no wildcard or setuid helper.
            CHROMIUM_APPARMOR_PROFILE = pkgs.writeText "zhongdou-chromium.apparmor" ''
              abi <abi/4.0>,
              include <tunables/global>

              profile zhongdou-chromium "${pkgs.chromium.browser}/libexec/chromium/chromium" flags=(unconfined) {
                userns,
              }
            '';

            # Only pinned fonts and rendering rules may affect specimens.
            # makeFontsConf also reads XDG fonts and host configuration files.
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

            # Sarasa packages its regional faces in a TrueType Collection.
            # tools/build_site.py selects the SC face at collection index 1.
            SARASA_REGULAR_TTC = "${pkgs.sarasa-gothic}/share/fonts/truetype/Sarasa-Regular.ttc";

            # no-bash-allow: nix develop evaluates shellHook through its required shell interface.
            shellHook = ''
              # Keep stdout available for machine-readable task output such as
              # `nur --quiet panoptor list --json`.
              echo "Zhongdou Sans dev shell ready: use 'nur --help' to list project tasks." >&2
            '';
          };
        }
      );
    };
}
