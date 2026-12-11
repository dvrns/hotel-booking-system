
import httpx
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

URL = "http://127.0.0.1:8001/rooms/1/reserve"

booking_data = {
    "check_in": "2027-02-10",
    "check_out": "2027-02-12"
}

# Both clients start at the same time
barrier = Barrier(2)


def make_booking(client_number):
    with httpx.Client(timeout=30) as client:
        barrier.wait()

        response = client.post(
            URL,
            json=booking_data
        )

        print(
            f"Client {client_number}: "
            f"Status {response.status_code}"
        )

        print(response.text)

        return response.status_code


if __name__ == "__main__":

    print("Starting concurrent booking test...")

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(
            executor.map(make_booking, [1, 2])
        )

    print("\nFinal results:", results)

    assert results.count(200) == 1, (
        "Expected exactly one successful booking"
    )

    assert results.count(409) == 1, (
        "Expected one rejected duplicate booking"
    )

    print("\nTEST PASSED!")
    print("Only one client successfully booked the room.")
