CREATE FUNCTION current_actor() RETURNS uuid LANGUAGE sql STABLE AS $$
 SELECT nullif(current_setting('crm.actor_id', true), '')::uuid
$$;
CREATE POLICY own_membership_read ON memberships FOR SELECT USING (user_id = current_actor());
CREATE INDEX memberships_by_user ON memberships(user_id,tenant_id);
