import argparse
import logging
from pathlib import Path
from time import sleep
from uuid import uuid4

from psycopg import OperationalError

from api.job_worker import JobWorker
from api.postgres_job_queue import PostgresJobQueue
from api.postgres_job_store import PostgresJobStore


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--worker-id",
        default="worker-" + uuid4().hex[:8]
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(message)s"
    )

    queue = PostgresJobQueue()

    worker = JobWorker(
        args.worker_id,
        queue,
        PostgresJobStore(),
        Path(__file__).resolve().parent.parent
    )

    logging.info("Worker started: " + args.worker_id)

    try:
        while True:

            try:
                recovered = queue.recover_expired_jobs()

                if recovered > 0:
                    logging.info(
                        "Recovered jobs: " + str(recovered)
                    )

                result = worker.run_once()

                if result is None:
                    sleep(1)
                    continue

                logging.info(
                    "Job: " + result.job_id
                    + " | Status: " + result.status.value
                    + " | Completed: " + str(result.completed_images)
                )

            except OperationalError:
                logging.exception("Database connection error")
                sleep(2)

    except KeyboardInterrupt:
        logging.info("Worker stopped")


if __name__ == "__main__":
    main()
