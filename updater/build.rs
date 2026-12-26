use std::env;
use std::fs;
use std::path::PathBuf;
use std::process::Command;

fn main() {
    println!("cargo:rerun-if-changed=build.rs");
    println!("cargo:rerun-if-changed=assets/icon.ico");

    if env::var("CARGO_CFG_TARGET_OS").as_deref() != Ok("windows") {
        return;
    }

    let manifest_dir = PathBuf::from(env::var("CARGO_MANIFEST_DIR").expect("CARGO_MANIFEST_DIR"));
    let out_dir = PathBuf::from(env::var("OUT_DIR").expect("OUT_DIR"));
    let icon_path = manifest_dir.join("assets").join("icon.ico");
    if !icon_path.is_file() {
        println!("cargo:warning=Missing assets/icon.ico; skipping Windows resource embedding");
        return;
    }

    let pkg_ver = env::var("CARGO_PKG_VERSION").unwrap_or_else(|_| "0.1.0".to_string());
    let ver_parts: Vec<u16> = pkg_ver
        .split('.')
        .filter_map(|s| s.split('-').next()?.parse::<u16>().ok())
        .collect();
    let v0 = ver_parts.first().copied().unwrap_or(0);
    let v1 = ver_parts.get(1).copied().unwrap_or(1);
    let v2 = ver_parts.get(2).copied().unwrap_or(0);
    let v3 = ver_parts.get(3).copied().unwrap_or(0);

    let escaped_icon = icon_path.to_string_lossy().replace('\\', "\\\\");
    let rc_content = format!(
        r#"1 ICON "{escaped_icon}"

1 VERSIONINFO
FILEVERSION {v0},{v1},{v2},{v3}
PRODUCTVERSION {v0},{v1},{v2},{v3}
FILEFLAGSMASK 0x3fL
FILEFLAGS 0x0L
FILEOS 0x40004L
FILETYPE 0x1L
FILESUBTYPE 0x0L
BEGIN
    BLOCK "StringFileInfo"
    BEGIN
        BLOCK "040904b0"
        BEGIN
            VALUE "CompanyName", "Drakkhis\0"
            VALUE "FileDescription", "FantisFactory Updater\0"
            VALUE "FileVersion", "{pkg_ver}\0"
            VALUE "InternalName", "fantisfactory-updater.exe\0"
            VALUE "OriginalFilename", "FantisFactoryUpdater.exe\0"
            VALUE "ProductName", "FantisFactory Updater\0"
            VALUE "ProductVersion", "{pkg_ver}\0"
        END
    END
    BLOCK "VarFileInfo"
    BEGIN
        VALUE "Translation", 0x409, 1200
    END
END
"#
    );

    let rc_path = out_dir.join("app.rc");
    let res_path = out_dir.join("app.res");
    fs::write(&rc_path, rc_content).expect("failed to write app.rc");

    let status = Command::new("llvm-rc")
        .arg("/no-preprocess")
        .arg("/FO")
        .arg(&res_path)
        .arg(&rc_path)
        .status()
        .or_else(|_| {
            Command::new("rc.exe")
                .arg("/nologo")
                .arg("/fo")
                .arg(&res_path)
                .arg(&rc_path)
                .status()
        });

    match status {
        Ok(s) if s.success() => {
            println!("cargo:rustc-link-arg-bins={}", res_path.display());
        }
        Ok(s) => {
            panic!("Resource compiler exited with non-zero status: {s}");
        }
        Err(err) => {
            println!(
                "cargo:warning=Could not invoke llvm-rc or rc.exe ({err}); building without embedded Windows icon"
            );
        }
    }
}
