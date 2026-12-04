
import type {
    AnalyzedRoute,
    RiskLevel,
} from "../../types/trip";

import "./RouteResults.css";

interface RouteResultsProps {
    routes: AnalyzedRoute[];
    recommendedRouteId: number | null;
}

const riskColors: Record<RiskLevel, string> = {
    low: "low",
    moderate: "moderate",
    high: "high",
    severe: "severe",
    no_travel: "no-travel",
    unknown: "unknown",
};

function formatDuration(seconds: number) {
    const minutes = Math.round(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const remaining = minutes % 60;

    return hours > 0
        ? `${hours}h ${remaining}m`
        : `${remaining} min`;
}

function formatWeather(
    value: number | null,
    unit: string,
    decimals = 2
) {
    return value === null
        ? "Unknown"
        : `${value.toFixed(decimals)} ${unit}`;
}

function RouteResults({
    routes,
    recommendedRouteId,
}: RouteResultsProps) {

    return (
        <section className="route-results">

            <h2>Route Comparison</h2>

            <p className="route-results-description">
                Compare route distance, travel time,
                weather exposure, and safety.
            </p>

            <div className="route-results-grid">

                {routes.map((route) => {

                    const recommended =
                        route.route_id === recommendedRouteId;

                    const summary = route.summary;

                    return (
                        <article
                            key={route.route_id}
                            className={`route-result-card ${recommended ? "recommended" : ""
                                }`}
                        >

                            <div className="route-result-header">

                                <h3>Route {route.route_id}</h3>

                                <span
                                    className={`route-status ${recommended
                                        ? "recommended-status"
                                        : summary.eligible
                                            ? "eligible-status"
                                            : "ineligible-status"
                                        }`}
                                >
                                    {recommended
                                        ? "Recommended"
                                        : summary.has_no_travel
                                            ? "No Travel"
                                            : summary.has_unknown_weather
                                                ? "Weather Unknown"
                                                : "Alternative"}
                                </span>

                            </div>

                            <div className="route-main-metrics">

                                <div>
                                    <span>Distance</span>
                                    <strong>
                                        {summary.distance_miles.toFixed(2)} mi
                                    </strong>
                                </div>

                                <div>
                                    <span>Travel time</span>
                                    <strong>
                                        {formatDuration(route.duration_seconds)}
                                    </strong>
                                </div>

                                <div>
                                    <span>Estimated arrival</span>
                                    <strong>
                                        {new Date(route.arrival_time).toLocaleString()}
                                    </strong>
                                </div>

                                <div>
                                    <span>Average risk</span>
                                    <strong>
                                        {summary.average_risk === null
                                            ? "Unknown"
                                            : summary.average_risk.toFixed(2)}
                                    </strong>
                                </div>

                            </div>

                            <h4>Weather Risk Exposure</h4>

                            <div className="route-risk-metrics">

                                {[
                                    ["Low", summary.low_miles, "low"],
                                    ["Moderate", summary.moderate_miles, "moderate"],
                                    ["High", summary.high_miles, "high"],
                                    ["Severe", summary.severe_miles, "severe"],
                                    ["No Travel", summary.no_travel_miles, "no-travel"],
                                    ["Unknown", summary.unknown_miles, "unknown"],
                                ].map(([label, miles, color]) => (

                                    <div key={String(label)}>
                                        <span>{label}</span>
                                        <strong className={`risk-text ${color}`}>
                                            {Number(miles).toFixed(2)} mi
                                        </strong>
                                    </div>

                                ))}

                            </div>

                            <div className="route-eligibility">
                                Eligibility:{" "}
                                <strong>
                                    {summary.eligible ? "Eligible" : "Not eligible"}
                                </strong>
                            </div>

                            <details className="checkpoint-details">

                                <summary>
                                    View checkpoints ({route.checkpoint_count})
                                </summary>

                                <div className="checkpoint-table-wrapper">

                                    <table className="checkpoint-table">

                                        <thead>
                                            <tr>
                                                <th>ID</th>
                                                <th>Distance</th>
                                                <th>Estimated arrival</th>
                                                <th>Wind</th>
                                                <th>Rain</th>
                                                <th>Snow</th>
                                                <th>Risk</th>
                                            </tr>
                                        </thead>

                                        <tbody>

                                            {route.checkpoints.map((checkpoint) => (

                                                <tr key={checkpoint.checkpoint_id}>

                                                    <td>{checkpoint.checkpoint_id}</td>

                                                    <td>
                                                        {checkpoint.distance_miles.toFixed(2)} mi
                                                    </td>

                                                    <td>
                                                        {new Date(checkpoint.eta).toLocaleString()}
                                                    </td>

                                                    <td>
                                                        {formatWeather(
                                                            checkpoint.weather.wind_mph,
                                                            "mph",
                                                            1
                                                        )}
                                                    </td>

                                                    <td>
                                                        {formatWeather(
                                                            checkpoint.weather.rain_in_hr,
                                                            "in/hr",
                                                            3
                                                        )}
                                                    </td>

                                                    <td>
                                                        {formatWeather(
                                                            checkpoint.weather.snow_in_hr,
                                                            "in/hr",
                                                            2
                                                        )}
                                                    </td>

                                                    <td>
                                                        <span
                                                            className={`risk-badge ${riskColors[checkpoint.risk.level]
                                                                }`}
                                                        >
                                                            {checkpoint.risk.level.replace("_", " ")}
                                                        </span>
                                                    </td>

                                                </tr>

                                            ))}

                                        </tbody>

                                    </table>

                                </div>

                                <p className="checkpoint-note">
                                    Arrival times are displayed in your local timezone.
                                    Weather values correspond to the estimated checkpoint
                                    arrival time.
                                </p>

                            </details>

                        </article>
                    );

                })}

            </div>

        </section>
    );
}

export default RouteResults;
