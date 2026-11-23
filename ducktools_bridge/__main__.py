"""Einstiegspunkt: python -m ducktools_bridge"""

import logging
import sys

from . import APP_NAME, APP_VERSION, system


def main() -> int:
    system.setup_logging()
    log = logging.getLogger("ducktools_bridge")

    if not system.acquire_single_instance():
        system.message_box(f"{APP_NAME} läuft bereits.\nDu findest sie unten rechts im Infobereich (Tray).")
        return 0

    try:
        from . import config, server, tray
        from .media import MediaService

        settings = config.load()
        log.info("%s v%s startet, Einstellungen: %s", APP_NAME, APP_VERSION, settings.path)

        media = MediaService()
        media.start()

        server_error = None
        try:
            srv = server.start(settings, media)
        except OSError as e:
            srv = None
            server_error = e.strerror or str(e)
            log.error("Server konnte nicht starten: %s", e)

        tray.run(settings, server_error)

        if srv:
            srv.shutdown()
        log.info("Beendet")
        return 0
    except Exception as e:
        log.exception("Absturz")
        system.message_box(f"{APP_NAME} ist abgestürzt:\n{e}\n\nDetails im Log-Ordner.", error=True)
        return 1
    finally:
        system.release_single_instance()


if __name__ == "__main__":
    sys.exit(main())
