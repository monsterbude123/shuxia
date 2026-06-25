#[cfg_attr(mobile, tauri::mobile_entry_point)]
use tauri_plugin_shell::ShellExt;

pub fn run() {
  tauri::Builder::default()
    .plugin(tauri_plugin_shell::init())
    .setup(|app| {
      if cfg!(debug_assertions) {
        app.handle().plugin(
          tauri_plugin_log::Builder::default()
            .level(log::LevelFilter::Info)
            .build(),
        )?;
      }

      // ponytail: basic spawn-on-setup via shell plugin, full lifecycle in v1.0
      // 触发条件: 需要进程守护/重启/健康监控时升级为完整 lifecycle manager
      let handle = app.handle().clone();
      tauri::async_runtime::spawn(async move {
        // 解析 backend 目录路径（相对于 src-tauri 的上级目录）
        let backend_dir = std::env::current_dir()
          .unwrap_or_default()
          .parent()
          .map(|p| p.join("backend"))
          .unwrap_or_default();

        let venv_python = backend_dir.join(".venv").join("Scripts").join("python.exe");

        if !venv_python.exists() {
          log::warn!("Backend venv not found at {}, skip sidecar spawn", venv_python.display());
          return;
        }

        let python_path = venv_python.display().to_string();
        let backend_path = backend_dir.display().to_string();
        let script = format!(
          "Set-Location '{0}'; & '{1}' -B -m uvicorn main:app --host 127.0.0.1 --port 8765 --log-level warning",
          backend_path, python_path
        );

        log::info!("Starting backend sidecar...");

        let shell = handle.shell();
        match shell
          .command("powershell")
          .args(["-NoProfile", "-NoLogo", "-Command", &script])
          .spawn()
        {
          Ok((_rx, _child)) => {
            log::info!("Backend sidecar spawned successfully");
          }
          Err(e) => {
            log::warn!("Backend sidecar spawn failed: {}", e);
          }
        }
      });

      Ok(())
    })
    .run(tauri::generate_context!())
    .expect("error while running tauri application");
}
