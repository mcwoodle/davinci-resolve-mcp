# WSL Support for DaVinci Resolve MCP

This directory contains the components that enable communication between a WSL2 (Linux) environment and DaVinci Resolve running on the Windows host.

## The Problem

DaVinci Resolve's scripting API relies on `fusionscript.dll`, which is a Windows-native library. Python running inside WSL (Linux) cannot load Windows `.dll` files. Therefore, we cannot connect to Resolve directly from a Linux Python process unless the Linux version of Resolve is installed.

## The Solution: WSL Bridge Launcher

We use a "Launcher" approach to bridge the gap:

1. **Launcher Script**: [wsl_bridge_launcher.py](./wsl_bridge_launcher.py) runs in WSL.
2. **Path Translation**: It uses `wslpath` to convert WSL paths (like `/home/...`) to Windows UNC paths (like `\\wsl.localhost\Ubuntu\...`).
3. **Cross-OS Execution**: It spawns the main server (`src/server.py`) using the Windows host's Python interpreter (`python.exe`).
4. **Transparent Proxy**: Standard Input/Output (stdio) is proxied transparently. The MCP client in WSL thinks it's talking to a local script, but the actual logic is executed by Windows Python, which *can* load the Resolve scripting library.

## Architecture

```text
  [ MCP Client ] (e.g. VSCode remote-wsl connection)
        │
        ▼ (stdio)
  [ wsl_bridge_launcher.py ] (WSL / Linux Python)
        │
        ▼ (cross-OS execution via python.exe)
  [ src/server.py ] (Windows Python)
        │
        ▼ (native DLL load)
  [ DaVinci Resolve ] (Windows Host)
```

## Requirements

- **Windows Python**: Python must be installed on the Windows host and available in the Windows PATH as `python.exe`.
- **WSL Interop**: WSL must have interop enabled (default) to allow running Windows binaries from Linux.
- **Dependencies**: The `mcp` and `httpx` packages must be installed in the Windows Python environment. The `install.py` script attempts to do this automatically.


## Gotchas - POC Notes

This support was added because I (mcwoodle) use Windows as my primary OS, but I prefer to develop using Linux.  I use VSCode with the remote-wsl extension to connect to my WSL instance, and I want to be able to use this MCP server to control DaVinci Resolve running on my Windows host.  For most people, it makes much more sense to run the MCP server on Windows directly, but this is a potentially useful pattern for those who prefer to develop in Linux.

The python virtual environment setup is also a bit wonky since you need separate venv/'s for the Windows host and the WSL instance.  It's currently the main barrier to pushing this to an actual release.
