import argparse
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CheckResult:
    url: str
    is_up: bool
    status_code: int | None
    response_time_ms: float
    error: str | None = None


class UptimeMonitor:
    def __init__(self, timeout: float = 5.0, max_workers: int = 10) -> None:
        self.timeout = timeout
        self.max_workers = max_workers

    def _check_single_url(self, url: str) -> CheckResult:
        normalized_url = url if url.startswith(("http://", "https://")) else f"https://{url}"
        request = Request(
            normalized_url,
            headers={"User-Agent": "Python-Uptime-Monitor/1.0"},
        )
        start_time = time.perf_counter()

        try:
            with urlopen(request, timeout=self.timeout) as response:
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                status = response.getcode()
                return CheckResult(
                    url=normalized_url,
                    is_up=200 <= status < 400,
                    status_code=status,
                    response_time_ms=round(elapsed_ms, 2),
                )
        except HTTPError as e:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            return CheckResult(
                url=normalized_url,
                is_up=False,
                status_code=e.code,
                response_time_ms=round(elapsed_ms, 2),
                error=f"HTTP Error: {e.reason}",
            )
        except URLError as e:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            return CheckResult(
                url=normalized_url,
                is_up=False,
                status_code=None,
                response_time_ms=round(elapsed_ms, 2),
                error=f"Connection Error: {e.reason}",
            )
        except TimeoutError:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            return CheckResult(
                url=normalized_url,
                is_up=False,
                status_code=None,
                response_time_ms=round(elapsed_ms, 2),
                error="Request timed out",
            )

    def check_urls(self, urls: list[str]) -> list[CheckResult]:
        results: list[CheckResult] = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_url = {
                executor.submit(self._check_single_url, url): url for url in urls
            }
            for future in as_completed(future_to_url):
                results.append(future.result())
        return sorted(results, key=lambda r: r.url)


def load_urls_from_file(file_path: Path) -> list[str]:
    if not file_path.exists() or not file_path.is_file():
        raise FileNotFoundError(f"URL list file not found: {file_path}")

    with file_path.open("r", encoding="utf-8") as f:
        return [
            line.strip()
            for line in f
            if line.strip() and not line.strip().startswith("#")
        ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Concurrent CLI website availability and latency monitor."
    )
    parser.add_argument(
        "file",
        type=Path,
        help="Path to a text file containing URLs (one per line)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="Request timeout in seconds (default: 5.0)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=10,
        help="Maximum number of concurrent threads (default: 10)",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        default=None,
        help="Optional path to save the report as a JSON file",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        urls = load_urls_from_file(args.file)
        if not urls:
            logger.warning("No valid URLs found in the provided file.")
            return

        logger.info("Checking %d URLs using %d threads...", len(urls), args.workers)
        monitor = UptimeMonitor(timeout=args.timeout, max_workers=args.workers)
        results = monitor.check_urls(urls)

        up_count = sum(1 for r in results if r.is_up)
        logger.info("Completed: %d/%d sites are UP.", up_count, len(results))

        for res in results:
            status_label = "UP" if res.is_up else "DOWN"
            code_str = str(res.status_code) if res.status_code else "N/A"
            error_info = f" | Error: {res.error}" if res.error else ""
            print(
                f"[{status_label}] {res.url:<35} | Status: {code_str:<4} | "
                f"Time: {res.response_time_ms:>7.2f} ms{error_info}"
            )

        if args.json_output:
            with args.json_output.open("w", encoding="utf-8") as f:
                json.dump([asdict(r) for r in results], f, indent=2)
            logger.info("Report saved to %s", args.json_output)

    except FileNotFoundError as e:
        logger.error(e)


if __name__ == "__main__":
    main()
