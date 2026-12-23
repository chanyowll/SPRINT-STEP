-- STEP Hub: Mixed-Method Analysis (mid-program results), one private row per team.
-- Run in the Supabase SQL Editor. Safe to run again.
--
-- Each team reads only its own row: its own participants (my_team_id), anyone assigned
-- to that team (my_teams, e.g. DOST-PCIEERD contacts), admins and the tech team.
-- Mentors, panelists, trainers and other teams get nothing unless they are assigned.
-- `released` lets the STEP team hold a team's results until its mentor has checked them.

CREATE TABLE IF NOT EXISTS public.team_midprogram (
  team_id     text PRIMARY KEY REFERENCES public.teams(id) ON DELETE CASCADE,
  released    boolean NOT NULL DEFAULT false,
  run_id      text,
  prepared_on date,
  payload     jsonb NOT NULL,
  updated_at  timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.team_midprogram ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.team_midprogram FROM anon;

DROP POLICY IF EXISTS team_midprogram_select ON public.team_midprogram;
DROP POLICY IF EXISTS team_midprogram_insert ON public.team_midprogram;
DROP POLICY IF EXISTS team_midprogram_update ON public.team_midprogram;
DROP POLICY IF EXISTS team_midprogram_delete ON public.team_midprogram;

CREATE POLICY team_midprogram_select ON public.team_midprogram FOR SELECT TO authenticated USING (
  public.has_role('admin') OR public.is_tech()
  OR (released AND (team_id = public.my_team_id() OR team_id = ANY (public.my_teams())))
);
CREATE POLICY team_midprogram_insert ON public.team_midprogram FOR INSERT TO authenticated
  WITH CHECK (public.has_role('admin') OR public.is_tech());
CREATE POLICY team_midprogram_update ON public.team_midprogram FOR UPDATE TO authenticated
  USING (public.has_role('admin') OR public.is_tech())
  WITH CHECK (public.has_role('admin') OR public.is_tech());
CREATE POLICY team_midprogram_delete ON public.team_midprogram FOR DELETE TO authenticated
  USING (public.has_role('admin') OR public.is_tech());

-- release one team (or all) once its mentor has confirmed the findings:
--   UPDATE public.team_midprogram SET released = true WHERE team_id = 'g1';
--   UPDATE public.team_midprogram SET released = true;
