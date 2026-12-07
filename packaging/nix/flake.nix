# Copyright 2026 Murat A. Genc. Apache-2.0.
{
  description = "gencai @VERSION@ by Murat A. Genc";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAll = nixpkgs.lib.genAttrs systems;
    in {
      packages = forAll (system:
        let pkgs = import nixpkgs { inherit system; }; in {
          default = pkgs.python3Packages.buildPythonApplication {
            pname = "gencai";
            version = "@VERSION@";
            src = ./.;
            pyproject = true;
            build-system = [ pkgs.python3Packages.setuptools ];
            doCheck = true;
            checkPhase = "python -m unittest discover -s tests -t .";
            postInstall = ''
              $out/bin/gencai --version
              $out/bin/gencai hw --no-save
            '';
            meta = with pkgs.lib; {
              description = "Statically checked language with exact money and friendly errors";
              homepage = "https://github.com/muratagenc/gencai";
              license = licenses.asl20;
              maintainers = [];
              platforms = platforms.unix;
            };
          };
        });
      apps = forAll (system: {
        default = { type = "app"; program = "${self.packages.${system}.default}/bin/gencai"; };
      });
    };
}
