import RouteResults from "./RouteResults";
import TripMap from "./TripMap";
import { useState } from "react";
import type { FormEvent } from "react";
import { useMutation } from "@tanstack/react-query";
import { isAxiosError } from "axios";

import { analyzeTrip } from "../../api/analysis";

function getDefaultDepartureTime() {
    const date = new Date(Date.now() + 60 * 60 * 1000);
    const offset = date.getTimezoneOffset() * 60000;

    return new Date(date.getTime() - offset)
        .toISOString()
        .slice(0, 16);
}

function TripSearch() {
    const [origin, setOrigin] = useState("");
    const [destination, setDestination] = useState("");

    const [departureTime, setDepartureTime] = useState(
        getDefaultDepartureTime
    );

    const [loadWeight, setLoadWeight] = useState("35000");
    const [intervalMiles, setIntervalMiles] = useState("25");

    const mutation = useMutation({
        mutationFn: analyzeTrip,
    });

    function handleSubmit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();

        mutation.mutate({
            origin: origin.trim(),
            destination: destination.trim(),
            departure_time: new Date(departureTime).toISOString(),
            load_weight: Number(loadWeight),
            interval_miles: Number(intervalMiles) as 10 | 25 | 50,
        });
    }

    const errorMessage = isAxiosError(mutation.error)
        ? (
            mutation.error.response?.data?.error ||
            mutation.error.message
        )
        : mutation.error?.message;

    const result = mutation.data;

    return (
        <section style={{ width: "min(100%, 900px)" }}>
            <form
                onSubmit={handleSubmit}
                style={{
                    display: "grid",
                    gap: "18px",
                    padding: "24px",
                    background: "white",
                    borderRadius: "12px",
                    border: "1px solid #dce7ea",
                }}
            >
                <h2>Plan Your Truck Journey</h2>

                <div>
                    <label htmlFor="origin">Origin</label>
                    <input
                        id="origin"
                        type="text"
                        value={origin}
                        onChange={(e) => setOrigin(e.target.value)}
                        placeholder="Enter starting location"
                        required
                        maxLength={500}
                        style={{ width: "100%", padding: "12px" }}
                    />
                </div>

                <div>
                    <label htmlFor="destination">Destination</label>
                    <input
                        id="destination"
                        type="text"
                        value={destination}
                        onChange={(e) => setDestination(e.target.value)}
                        placeholder="Enter destination"
                        required
                        maxLength={500}
                        style={{ width: "100%", padding: "12px" }}
                    />
                </div>

                <div>
                    <label htmlFor="departure">
                        Departure Date and Time
                    </label>
                    <input
                        id="departure"
                        type="datetime-local"
                        value={departureTime}
                        onChange={(e) => setDepartureTime(e.target.value)}
                        required
                        style={{ width: "100%", padding: "12px" }}
                    />
                </div>

                <div>
                    <label htmlFor="loadWeight">
                        Cargo Weight (lb)
                    </label>
                    <input
                        id="loadWeight"
                        type="number"
                        min="0"
                        step="1"
                        value={loadWeight}
                        onChange={(e) => setLoadWeight(e.target.value)}
                        required
                        style={{ width: "100%", padding: "12px" }}
                    />
                </div>

                <div>
                    <label htmlFor="interval">
                        Weather Checkpoint Interval
                    </label>

                    <select
                        id="interval"
                        value={intervalMiles}
                        onChange={(e) => setIntervalMiles(e.target.value)}
                        style={{ width: "100%", padding: "12px" }}
                    >
                        <option value="10">Every 10 miles</option>
                        <option value="25">Every 25 miles</option>
                        <option value="50">Every 50 miles</option>
                    </select>
                </div>

                <button
                    type="submit"
                    disabled={mutation.isPending}
                    style={{
                        padding: "14px",
                        background: "#075B63",
                        color: "white",
                        border: "none",
                        borderRadius: "8px",
                        cursor: "pointer",
                    }}
                >
                    {mutation.isPending
                        ? "Analyzing Trip..."
                        : "Analyze Trip"}
                </button>
            </form>

            {mutation.isPending && (
                <p>Generating routes and analyzing weather conditions...</p>
            )}

            {mutation.isError && (
                <p role="alert" style={{ color: "#dc2626" }}>
                    Analysis failed: {errorMessage}
                </p>
            )}

            {result && (
                <section style={{ marginTop: "30px" }}>
                    <h2>Trip Analysis Results</h2>

                    <p>Routes generated: {result.route_count}</p>

                    <p>
                        Cargo weight: {result.load_weight.toLocaleString()} lb
                    </p>

                    <p>
                        Sampling interval: {result.interval_miles} miles
                    </p>

                    {result.warnings.map((warning, index) => (
                        <p key={index} style={{ color: "#b45309" }}>
                            {warning}
                        </p>
                    ))}

                    <h3>Route Recommendation</h3>

                    {result.recommendation.recommended_route_id !== null ? (
                        <p>
                            Recommended Route:{" "}
                            <strong>
                                {result.recommendation.recommended_route_id}
                            </strong>
                        </p>
                    ) : (
                        <p style={{ color: "#dc2626" }}>
                            No eligible route is available.
                        </p>
                    )}

                    {result.routes.length > 0 && (
                        <TripMap
                            routes={result.routes}
                            recommendedRouteId={
                                result.recommendation.recommended_route_id
                            }
                            departureTime={result.departure_time}
                            loadWeight={result.load_weight}
                        />
                    )}

                    <RouteResults
                        routes={result.routes}
                        recommendedRouteId={
                            result.recommendation.recommended_route_id
                        }
                    />
                </section>
            )}
        </section>
    );
}

export default TripSearch;
