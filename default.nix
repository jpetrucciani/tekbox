{ pkgs ? import
    (fetchTarball {
      # nixup: pin=jpetrucciani/nix;
      name = "jpetrucciani-2026-12-27";
      url = "https://github.com/jpetrucciani/nix/archive/03d97b7aa0e088147dfcca84a09b377f0f9c9b14.tar.gz";
      sha256 = "1jqkcgy7ifis3aiyq5n6c842d2gkkwaxirvn7ffcl5ildx78nwsa";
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
