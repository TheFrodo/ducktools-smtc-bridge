# Datei-Eigenschaften der Exe (Rechtsklick → Eigenschaften → Details). Wird von bridge.spec gelesen.
# Version wird beim Build aus ducktools_bridge/__init__.py eingesetzt.
VSVersionInfo(
    ffi=FixedFileInfo(filevers={vt}, prodvers={vt}, mask=0x3F, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
    kids=[
        StringFileInfo([
            StringTable("040704B0", [
                StringStruct("CompanyName", "DuckTools"),
                StringStruct("FileDescription", "DuckTools SMTC-Bridge"),
                StringStruct("FileVersion", "{v}"),
                StringStruct("InternalName", "DuckTools-SMTC-Bridge"),
                StringStruct("OriginalFilename", "DuckTools-SMTC-Bridge.exe"),
                StringStruct("ProductName", "DuckTools SMTC-Bridge"),
                StringStruct("ProductVersion", "{v}"),
            ])
        ]),
        VarFileInfo([VarStruct("Translation", [0x0407, 1200])]),
    ],
)
