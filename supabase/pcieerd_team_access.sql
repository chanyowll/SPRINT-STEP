-- =====================================================================
-- STEP Hub — DOST-PCIEERD team access (role name: DOST-PCIEERD)
-- Facilitator role: sees the work and submissions of the assigned teams
-- only; not admin, not tech. "Full access" = all ten teams.
-- Teams: g1 POSTe, g2 SINAG, g3 BRICKS, g4 HATTS, g5 ZEOSKIN,
--        g6 CAPPS, g7 SPArC, g8 meSHM, g9 SFRSCC, g10 LASER
-- Run once in the Supabase SQL Editor. Safe to run more than once.
-- =====================================================================
INSERT INTO public.role_invites (email, role, role_label, full_name, initials, team_id, teams, institution)
SELECT v.email, 'facilitator', 'DOST-PCIEERD', v.full_name, v.initials, NULL, v.teams, 'DOST-PCIEERD'
FROM (VALUES
 ('matthewjacob.nido@pcieerd.dost.gov.ph',     'Matthew Jacob Nido',         'MN', ARRAY['g4']),
 ('kisha.picpican@pcieerd.dost.gov.ph',        'Kisha Grace Picpican',       'KP', ARRAY['g4','g9','g8']),
 ('christopher.ferrer@pcieerd.dost.gov.ph',    'Christopher Welbourne Ferrer','CF', ARRAY['g6']),
 ('aubrey.capuyan@pcieerd.dost.gov.ph',        'Aubrey Joy Capuyan',         'AC', ARRAY['g6','g5']),
 ('belmar.delacruz@pcieerd.dost.gov.ph',       'Belmar Dela Cruz',           'BD', ARRAY['g9','g7']),
 ('dylan.duran@pcieerd.dost.gov.ph',           'Dylan Derrick Duran',        'DD', ARRAY['g1']),
 ('chrysler.depnag@pcieerd.dost.gov.ph',       'Chrysler Kane Depnag',       'CD', ARRAY['g1']),
 ('brent.asistio@pcieerd.dost.gov.ph',         'Brent Austin U. Asistio',    'BA', ARRAY['g8']),
 ('dolf.montecillo@pcieerd.dost.gov.ph',       'Dolf Mirelle Montecillo',    'DM', ARRAY['g10']),
 ('michaela.operario@pcieerd.dost.gov.ph',     'Michaelangelo Operario',     'MO', ARRAY['g10']),
 ('anthon.toledano@pcieerd.dost.gov.ph',       'Anthon Jay Toledano',        'AT', ARRAY['g2']),
 ('zenniamarie.granado@pcieerd.dost.gov.ph',   'Zennia Marie Granado',       'ZG', ARRAY['g2']),
 ('kristinegayle.mojica@pcieerd.dost.gov.ph',  'Kristine Gayle Mojica',      'KM', ARRAY['g3']),
 ('leean.basaen@pcieerd.dost.gov.ph',          'Leean Basaen',               'LB', ARRAY['g3','g7']),
 ('markjoshua.halili@pcieerd.dost.gov.ph',     'Mark Joshua Halili',         'MH', ARRAY['g1','g2','g3','g4','g5','g6','g7','g8','g9','g10']),
 ('jake.salvaleon@pcieerd.dost.gov.ph',        'Jake Salvaleon',             'JS', ARRAY['g1','g2','g3','g4','g5','g6','g7','g8','g9','g10'])
) AS v(email, full_name, initials, teams)
ON CONFLICT (email) DO UPDATE SET role = EXCLUDED.role, role_label = EXCLUDED.role_label,
  full_name = EXCLUDED.full_name, initials = EXCLUDED.initials, team_id = NULL,
  teams = EXCLUDED.teams, institution = EXCLUDED.institution;

-- anyone who already has an account gets the same access now
UPDATE public.profiles p
   SET role = i.role, role_label = i.role_label, team_id = NULL, teams = i.teams, institution = i.institution
  FROM public.role_invites i
 WHERE lower(p.email) = lower(i.email)
   AND i.role_label = 'DOST-PCIEERD';

-- check
SELECT 'invite' AS what, email, role, role_label, teams FROM public.role_invites WHERE role_label = 'DOST-PCIEERD'
UNION ALL
SELECT 'account', email, role, role_label, teams FROM public.profiles WHERE role_label = 'DOST-PCIEERD'
ORDER BY 1, 2;
