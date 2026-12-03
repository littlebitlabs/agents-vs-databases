-- The cluster's nodes, as the YSQL layer sees them.
SELECT host, cloud, region, zone, node_type FROM yb_servers() ORDER BY host;
