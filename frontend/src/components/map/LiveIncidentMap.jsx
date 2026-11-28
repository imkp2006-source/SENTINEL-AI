import { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

const DEFAULT_CENTER = [12.9716, 77.5946];
const DEFAULT_ZOOM = 13;

const OSM_TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";

const SEVERITY_COLORS = {
  LOW: "#10b981",
  MODERATE: "#f59e0b",
  HIGH: "#f97316",
  CRITICAL: "#ef4444",
};

function escapeHtml(text) {
  return String(text ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function buildPopupHtml(incident) {
  const severity = (incident.severity || "MODERATE").toUpperCase();
  const status = (incident.status || "UNVERIFIED").toUpperCase();
  const color = SEVERITY_COLORS[severity] || SEVERITY_COLORS.MODERATE;

  return `
    <div class="map-popup-card">
      <div class="map-popup-header">
        <span class="map-popup-id">${escapeHtml(incident.id)}</span>
        <span class="map-popup-badge" style="background:${color}22; color:${color}; border: 1px solid ${color}55;">
          ${escapeHtml(severity)}
        </span>
      </div>
      <h4 class="map-popup-title">${escapeHtml(incident.title)}</h4>
      <div class="map-popup-meta">
        <span class="map-popup-loc">📍 ${escapeHtml(incident.location)}</span>
        <span class="map-popup-status">Status: <strong>${escapeHtml(status)}</strong></span>
      </div>
      <p class="map-popup-desc">${escapeHtml(incident.description || "No description logged.")}</p>
      ${incident.isSample ? '<div class="map-popup-sample">DEMO POINT · Fictional Coordinates</div>' : ""}
    </div>
  `;
}

export default function LiveIncidentMap({
  incidents,
  selectedIncidentId = "",
  isLoading = false,
  error = "",
  usingFallback = false,
  hasActiveFilters = false,
  onSelectIncident,
}) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markersLayerRef = useRef(null);
  const tileLayerRef = useRef(null);
  const markersByIdRef = useRef(new Map());

  const [mapTheme, setMapTheme] = useState("dark");
  const [tilesOffline, setTilesOffline] = useState(false);
  const [tileWarning, setTileWarning] = useState("");

  const mappableIncidents = useMemo(
    () =>
      incidents.filter(
        (item) =>
          typeof item.latitude === "number" &&
          Number.isFinite(item.latitude) &&
          typeof item.longitude === "number" &&
          Number.isFinite(item.longitude)
      ),
    [incidents]
  );

  // Initialize Leaflet map once on mount and observe container resizes.
  useEffect(() => {
    const container = mapContainerRef.current;
    if (!container || mapInstanceRef.current) return;

    const map = L.map(container, {
      center: DEFAULT_CENTER,
      zoom: DEFAULT_ZOOM,
      zoomControl: true,
      attributionControl: false,
    });

    markersLayerRef.current = L.layerGroup().addTo(map);
    mapInstanceRef.current = map;

    const invalidate = () => {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.invalidateSize({ pan: false });
      }
    };

    const frameId = requestAnimationFrame(invalidate);
    const timerId = setTimeout(invalidate, 250);

    let resizeObserver = null;
    if (typeof ResizeObserver !== "undefined") {
      resizeObserver = new ResizeObserver(invalidate);
      resizeObserver.observe(container);
    }

    return () => {
      cancelAnimationFrame(frameId);
      clearTimeout(timerId);
      if (resizeObserver) resizeObserver.disconnect();
      map.remove();
      mapInstanceRef.current = null;
      markersLayerRef.current = null;
      tileLayerRef.current = null;
    };
  }, []);

  // Manage OpenStreetMap tile layer (CSS filter handles dark tactical styling without API keys).
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (tileLayerRef.current) {
      map.removeLayer(tileLayerRef.current);
      tileLayerRef.current = null;
    }

    if (tilesOffline) {
      return;
    }

    let errorCount = 0;
    let loadedAnyTile = false;

    const layer = L.tileLayer(OSM_TILE_URL, { maxZoom: 19 });

    layer.on("tileload", () => {
      loadedAnyTile = true;
      setTileWarning("");
    });

    layer.on("tileerror", () => {
      errorCount += 1;
      if (!loadedAnyTile && errorCount >= 3) {
        setTilesOffline(true);
        setTileWarning(
          "OpenStreetMap tiles could not be reached. Showing tactical coordinate grid and markers."
        );
      }
    });

    layer.addTo(map);
    tileLayerRef.current = layer;

    return () => {
      layer.off();
      if (mapInstanceRef.current && mapInstanceRef.current.hasLayer(layer)) {
        mapInstanceRef.current.removeLayer(layer);
      }
      if (tileLayerRef.current === layer) {
        tileLayerRef.current = null;
      }
    };
  }, [tilesOffline]);

  // Render incident markers and sync selection.
  useEffect(() => {
    const map = mapInstanceRef.current;
    const layer = markersLayerRef.current;
    if (!map || !layer) return;

    layer.clearLayers();
    markersByIdRef.current.clear();

    if (mappableIncidents.length === 0) {
      map.setView(DEFAULT_CENTER, DEFAULT_ZOOM, { animate: false });
      return;
    }

    const bounds = [];
    mappableIncidents.forEach((incident) => {
      const severity = (incident.severity || "MODERATE").toUpperCase();
      const fillColor = SEVERITY_COLORS[severity] || SEVERITY_COLORS.MODERATE;
      const isSelected = incident.id === selectedIncidentId;

      const marker = L.circleMarker([incident.latitude, incident.longitude], {
        radius: isSelected ? 12 : severity === "CRITICAL" ? 10 : 8,
        fillColor,
        color: isSelected ? "#38bdf8" : "#ffffff",
        weight: isSelected ? 3 : 1.5,
        opacity: 0.95,
        fillOpacity: isSelected ? 0.95 : 0.85,
        className: severity === "CRITICAL" ? "pulsing-marker" : "",
      });

      marker.bindPopup(buildPopupHtml(incident));
      marker.on("click", () => {
        if (onSelectIncident) onSelectIncident(incident.id);
      });
      marker.addTo(layer);
      markersByIdRef.current.set(incident.id, marker);
      bounds.push([incident.latitude, incident.longitude]);
    });

    if (selectedIncidentId && markersByIdRef.current.has(selectedIncidentId)) {
      const selectedMarker = markersByIdRef.current.get(selectedIncidentId);
      const latLng = selectedMarker.getLatLng();
      map.setView(latLng, Math.max(map.getZoom(), 14), { animate: false });
      selectedMarker.openPopup();
    } else if (bounds.length === 1) {
      map.setView(bounds[0], 14, { animate: false });
    } else if (bounds.length > 1) {
      map.fitBounds(bounds, { padding: [40, 40], maxZoom: 15, animate: false });
    }
  }, [mappableIncidents, selectedIncidentId, onSelectIncident]);

  function handleResetView() {
    if (!mapInstanceRef.current || mappableIncidents.length === 0) return;
    const bounds = mappableIncidents.map((i) => [i.latitude, i.longitude]);
    mapInstanceRef.current.fitBounds(bounds, { padding: [40, 40], maxZoom: 15 });
  }

  function handleToggleTheme() {
    setTileWarning("");
    setTilesOffline(false);
    setMapTheme((prev) => (prev === "dark" ? "osm" : "dark"));
  }

  const selectedIncident = incidents.find((item) => item.id === selectedIncidentId);
  const useDarkOsmFilter = mapTheme === "dark";

  return (
    <div className="panel map-panel" aria-label="Incident geospatial radar map">
      <div className="panel-header">
        <div className="panel-title-group">
          <div className="panel-title-row">
            <span className="panel-radar-dot" aria-hidden="true" />
            <h2 className="panel-title">GEOSPATIAL SITUATION MAP</h2>
          </div>
          <p className="panel-subtitle">
            {usingFallback
              ? "Displaying local telemetry points (FastAPI offline)"
              : "Live coordinate telemetry from GET /api/incidents"}
          </p>
        </div>

        <div className="map-header-controls">
          <span className="panel-tag">
            {mappableIncidents.length} Mapped / {incidents.length} Total
          </span>
          <button type="button" className="map-ctrl-btn" onClick={handleResetView}>
            Fit All
          </button>
          <button type="button" className="map-ctrl-btn" onClick={handleToggleTheme}>
            {mapTheme === "dark" ? "Standard Layer" : "Dark Tactical Layer"}
          </button>
        </div>
      </div>

      {error && (
        <div className="incident-error-banner" role="alert">
          <strong>Map Notice:</strong> {error}
        </div>
      )}

      {tileWarning && (
        <div className="map-unmapped-notice" role="status">
          {tileWarning}
        </div>
      )}

      <div className="live-map-wrapper">
        <div
          ref={mapContainerRef}
          className={`live-map-canvas ${useDarkOsmFilter ? "live-map-canvas--dark-osm" : ""}`}
        />
        {isLoading && (
          <div className="map-overlay-state" role="status">
            <div>
              <div className="loading-spinner" />
              <span>Synchronizing incident coordinates...</span>
            </div>
          </div>
        )}
        {!isLoading && mappableIncidents.length === 0 && (
          <div className="map-overlay-state">
            {hasActiveFilters
              ? "No coordinates match active filters."
              : "No geolocated incidents found in telemetry feed."}
          </div>
        )}
      </div>

      <div className="map-footer-bar">
        <div className="map-legend" aria-label="Severity Legend">
          <span className="legend-item">
            <span className="legend-swatch swatch-critical" /> CRITICAL
          </span>
          <span className="legend-item">
            <span className="legend-swatch swatch-high" /> HIGH
          </span>
          <span className="legend-item">
            <span className="legend-swatch swatch-moderate" /> MODERATE
          </span>
          <span className="legend-item">
            <span className="legend-swatch swatch-low" /> LOW
          </span>
        </div>
        {selectedIncident && (
          <div className="map-selected-ticker">
            Inspecting: <strong>{selectedIncident.id}</strong> ({selectedIncident.location})
          </div>
        )}
      </div>
    </div>
  );
}
