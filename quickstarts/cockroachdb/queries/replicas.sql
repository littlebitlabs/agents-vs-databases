-- Behind that query: the range holding attendance, the node holding its lease, and the zone of each replica.
SELECT lease_holder,
       substring(lease_holder_locality FROM 'zone=([^,]+)') AS lease_zone,
       replicas,
       ARRAY(SELECT substring(l FROM 'zone=([^,]+)') FROM unnest(replica_localities) AS l) AS replica_zones
FROM [SHOW RANGE FROM TABLE attendance FOR ROW (1)];
