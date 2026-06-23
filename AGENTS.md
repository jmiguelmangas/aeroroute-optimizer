# AeroRoute optimizer rules

Read `README.md` and `docs/` before modifying this package. Keep it pure and
deterministic: no FastAPI, SQLAlchemy, network client, MLX, or environment
reads in domain modules. Use SI internally, GeographicLib WGS84 for geodesy,
explicit solver diagnostics, and stable tie-breaking.
