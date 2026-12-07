#!/bin/sh
# Gaia DR3 cone around M67 (0.7 deg, G<20), no cut on parallax value
curl -sS --fail -o data/m67_gaia.csv "https://gea.esac.esa.int/tap-server/tap/sync" \
  --data-urlencode "REQUEST=doQuery" --data-urlencode "LANG=ADQL" --data-urlencode "FORMAT=csv" \
  --data-urlencode "QUERY=SELECT source_id, ra, dec, parallax, parallax_error, pmra, pmdec, pmra_error, pmdec_error, phot_g_mean_mag, bp_rp FROM gaiadr3.gaia_source WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', 132.846, 11.814, 0.7)) AND phot_g_mean_mag < 20 AND parallax IS NOT NULL"
