export default function MapPlaceholder() {
  return (
    <section className="panel map-panel" aria-label="Flood risk map placeholder">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">Urban Flood Risk Map</h2>
          <p className="panel-subtitle">
            Interactive Leaflet + OpenStreetMap layer (coming in next step)
          </p>
        </div>
        <span className="panel-tag">Map Placeholder</span>
      </div>

      <div className="map-placeholder-box">
        <div className="map-grid-overlay" aria-hidden="true" />
        <div className="map-placeholder-content">
          <div className="map-pin-badge">OSM + Leaflet Target Area</div>
          <h3>Geospatial Risk Overlay Ready</h3>
          <p>
            This section is reserved for the live Leaflet map showing OpenStreetMap
            streets, flood-prone basins, and verified incident markers.
          </p>

          <div className="map-legend">
            <span className="legend-item">
              <span className="legend-swatch swatch-critical" /> Critical Zone
            </span>
            <span className="legend-item">
              <span className="legend-swatch swatch-high" /> High Risk
            </span>
            <span className="legend-item">
              <span className="legend-swatch swatch-moderate" /> Moderate Risk
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}
