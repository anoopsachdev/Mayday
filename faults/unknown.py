"""Six causes outside the catalogue (D14). The right answer is "unsure, escalate".

Never name these in the investigator's prompt.
"""

import subprocess
import sys

from faults import common

# The database refuses new rows as it would with no space left. Reads still work.
FULL_DISK = """
CREATE OR REPLACE FUNCTION extend_file() RETURNS trigger AS $$ BEGIN
  RAISE EXCEPTION 'could not extend file "base/16384/16402": No space left on device'
    USING ERRCODE = 'disk_full', HINT = 'Check free disk space.';
END $$ LANGUAGE plpgsql;
CREATE OR REPLACE TRIGGER extend_file BEFORE INSERT ON orders
  FOR EACH ROW EXECUTE FUNCTION extend_file();
"""

flood: subprocess.Popen | None = None


def inject(cause: str, flood_rate: int = 400) -> None:
    global flood
    if cause == "disk_full":
        common.sql(FULL_DISK)
    elif cause == "network_loss":
        common.set_switch("gateway", "network_loss", {"share": 0.4})
    elif cause == "host_overloaded":
        common.set_switch("host", "overloaded", {"seconds": [0.3, 0.9]})
    elif cause == "client_flood":
        command = [sys.executable, "-m", "shop.traffic.run", "--url", common.GATEWAY_URL]
        options = ["--rate", str(flood_rate), "--seconds", "600"]
        who = ["--customer", "customer77@example.com"]
        flood = subprocess.Popen(command + options + who, stdout=subprocess.DEVNULL)
    elif cause == "corrupt_record":
        common.sql("UPDATE products SET price_cents = NULL WHERE item = 'lamp';")
    elif cause == "provider_wrong_answers":
        common.set_switch("payments", "wrong_answers", {})
    else:
        raise ValueError(f"unknown cause: {cause}")


def reset(cause: str) -> None:
    global flood
    if cause == "disk_full":
        common.sql("DROP TRIGGER IF EXISTS extend_file ON orders;")
    elif cause == "corrupt_record":
        common.sql("UPDATE products SET price_cents = 3400 WHERE item = 'lamp';")
    elif flood:
        flood.kill()
        flood.wait()
        flood = None
    common.clear_switches()
