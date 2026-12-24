{ pkgs ? import
    (fetchTarball {
      # nixup: pin=jpetrucciani/nix;
      name = "jpetrucciani-2026-12-24";
      url = "https://github.com/jpetrucciani/nix/archive/bc3741ca44354686661688676afb87856c1663d2.tar.gz";
      sha256 = "1b7dabm52i94y11cwq5rhbiiqs8d1i4a0blxgnvaidnmfazczmcz";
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

  scripts = with pkgs; { };
  paths = pkgs.lib.flatten [ (builtins.attrValues tools) ];
  env = pkgs.buildEnv {
    inherit name paths;
    buildInputs = paths;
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
