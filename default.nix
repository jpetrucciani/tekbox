{ pkgs ? import
    (fetchTarball {
      # nixup: pin=jpetrucciani/nix;
      name = "jpetrucciani-2027-01-02";
      url = "https://github.com/jpetrucciani/nix/archive/c96aef70cd1e1f4514329210b10fce7fb5d4f077.tar.gz";
      sha256 = "0wdq0m59ic6x5wjk52d7sdyyibsca5pph2nzfk9v6adxd3lkddcn";
    })
    { }

}:
let
  name = "tekbox";
  version = (builtins.fromTOML (builtins.readFile ./tektite.toml)).package.version;
  tektiteEnv = pkgs.lib.optionalAttrs pkgs.stdenv.hostPlatform.isLinux (
    let
      cc = "${pkgs.pkgsStatic.stdenv.cc}/bin/${pkgs.pkgsStatic.stdenv.cc.targetPrefix}cc";
      key =
        if pkgs.stdenv.hostPlatform.isAarch64
        then "TEKTITE_CC_AARCH64_UNKNOWN_LINUX_MUSL"
        else "TEKTITE_CC_X86_64_UNKNOWN_LINUX_MUSL";
    in
    { ${key} = cc; }
  );

  pkg = pkgs.buildTektite {
    pname = name;
    inherit version;
    src = pkgs.hax.filterSrc { path = ./.; };
    bin = name;
    doInstallCheck = true;
    installCheckPhase = ''
      runHook preInstallCheck
      "$out/bin/${name}" --version | grep -F "${version}"
      "$out/bin/${name}" --list | grep -qx "sha256sum"
      runHook postInstallCheck
    '';
  };

  jfmt = pkgs.jfmt {
    extraGlobalExcludes = [
      "target/**"
      "dist/**"
      "tmp/**"
      "tla/**"
      "docs/node_modules/**"
      "docs/.vitepress/cache/**"
      "docs/.vitepress/dist/**"
      "docs/pnpm-lock.yaml"
    ];
  };

  envVars = {
    NIXUP = "0.0.16";
  } // tektiteEnv;
  tools = with pkgs; {
    cli = [
      everystate
      jfmt
      nixup
      python3
    ];
    docs = [
      nodejs_22
      pnpm
    ];
    tektite = [ tektite ] ++ pkgs.lib.optionals pkgs.stdenv.hostPlatform.isLinux [ pkgs.pkgsStatic.stdenv.cc ];
    scripts = pkgs.lib.attrsets.attrValues scripts;
  };

  scripts = with pkgs; {
    fmtCheck = pog {
      name = "tekbox-fmt-check";
      strict = true;
      script = ''
        for f in src/*.tek tests/*.tek; do
          tektite fmt --check "$f"
        done
      '';
    };
    lint = pog {
      name = "tekbox-lint";
      strict = true;
      script = ''
        tektite lint --json . | python3 -c '
        import json, sys
        diagnostics = json.load(sys.stdin)
        bad = [d for d in diagnostics if d.get("severity") != "note"]
        for diagnostic in bad:
            print(diagnostic, file=sys.stderr)
        sys.exit(bool(bad))
        '
      '';
    };
    smoke = pog {
      name = "tekbox-smoke";
      strict = true;
      script = ''
        out=$(nix-build --no-out-link -A pkg)
        bin="$out/bin/tekbox"
        "$bin" --version
        test "$("$bin" --list | wc -l)" -eq 130
        "$bin" --completions bash >/dev/null
        ${lib.optionalString stdenv.hostPlatform.isLinux ''
          dynamic=$(${binutils}/bin/readelf -d "$bin")
          if grep -q '(NEEDED)' <<< "$dynamic"; then
            echo "expected a statically linked binary" >&2
            exit 1
          fi
        ''}
        python3 tests/smoke_binary.py "$bin"
      '';
    };
  };
  paths = pkgs.lib.flatten [ (builtins.attrValues tools) ];
  env = pkgs.buildEnv {
    inherit name paths;
    # Match mkShell.packages so the musl wrapper enables host hardening.
    nativeBuildInputs = paths;
  };
  bash = pkgs.bashInteractive;
  python = pkgs.python3;
  shell = pkgs.mkShell {
    inherit name;
    packages = paths;
    env = envVars;
  };
in
(env.overrideAttrs (old: {
  inherit name;
  env = (old.env or { }) // envVars;
})) // { inherit bash pkg python scripts shell; }
