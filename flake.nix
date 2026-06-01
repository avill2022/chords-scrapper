{
  description = "Lacuerda.net Chords Scraper";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = { self, nixpkgs, flake-utils }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = nixpkgs.legacyPackages.${system};
        
        pythonEnv = pkgs.python312.withPackages (ps: with ps; [
          requests

        ]);
      in
      {
        devShells.default = pkgs.mkShell {
          buildInputs = [
            pythonEnv
            pkgs.python312Packages.pip
            pkgs.python312Packages.virtualenv
          ];

          shellHook = ''
            echo "🎸 Lacuerda.net Scraper environment ready!"
            echo "Python: $(python --version)"
            echo "Dependencies: requests, beautifulsoup4, lxml"
            
            # Create virtualenv if it doesn't exist
            if [ ! -d ".venv" ]; then
              echo "Creating virtual environment..."
              python -m venv .venv
            fi
            
            source .venv/bin/activate
            echo "✅ Virtual environment activated"
            
            # Install packages (in case you want to add more later)
            pip install requests beautifulsoup4 lxml
          '';
        };

        # Optional: You can also build a runnable package
        packages.default = pkgs.stdenv.mkDerivation {
          name = "lacuerda-scraper";
          src = ./.;
          buildInputs = [ pythonEnv ];
          installPhase = ''
            mkdir -p $out/bin
            cp scraper.py $out/bin/lacuerda-scraper
            chmod +x $out/bin/lacuerda-scraper
            wrapProgram $out/bin/lacuerda-scraper \
              --prefix PATH : ${pythonEnv}/bin
          '';
        };
      });
}