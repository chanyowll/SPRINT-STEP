-- =====================================================================
-- STEP Hub — program schedule update (December 2026): weeks renumbered in date order
-- Run once in the Supabase SQL Editor. Safe to run more than once (it does nothing the second time).
--
--   OLD                                  NEW
--   W6  Checkpoint        Dec 17-18      W7  Checkpoint        Jan 7-8 (review Sat Jan 9)
--   W7  Go-to-Market      Jan 5 / Jan 9  W6  Go-to-Market      Dec 15 / Dec 19
--   W8  Selling           Jan 12 / 16    --  removed
--   W9  Pitching          Jan 19 / 23    W8  Pitching          Jan 12 / 16
--   W10 Tech Roadmapping  Jan 26 / 30    W9  Roadmapping + FASTRAC drafting  Jan 19 / 23
--   W11 FASTRAC Proposal  Feb 9 / 13     (merged into W9)
--   --                                   W10 Pre-Demo Day      Jan 26
--   W12 Demo Day Feb 18-19               W11 Demo Day / Graduation Feb 4-5
--   W5 learning session moves Tue Dec 8 -> Wed Dec 9.  Only future weeks change.
-- Everything it replaces is copied to the backup schema first.
-- =====================================================================
do $$
declare r record;
begin
  if exists (select 1 from information_schema.tables where table_schema = 'backup' and table_name = 'schedule_renumber_2026_12_done') then
    raise notice 'The schedule renumbering was already applied. Nothing changed.'; return;
  end if;

  create schema if not exists backup;
  create table if not exists backup.cal_links_2026_12       as select * from public.cal_links;
  create table if not exists backup.cal_mentoring_2026_12   as select * from public.cal_mentoring;
  create table if not exists backup.session_trainers_2026_12 as select * from public.session_trainers;
  create table if not exists backup.score_sheets_2026_12    as select * from public.score_sheets;
  create table if not exists backup.modules_2026_12         as select * from public.modules;
  create table if not exists backup.assignments_2026_12     as select * from public.assignments;
  create table if not exists backup.session_materials_2026_12 as select * from public.session_materials;

  -- 1. Zoom links (session_key starts with the date) and mentoring dates, moved with the week.
  --    Old W8 (Selling, Jan 11-17), the old no-session week and old W11 FASTRAC week (Feb 1-14) are dropped.
  delete from public.cal_links where substr(session_key,1,10)::date between '2027-01-11' and '2027-01-17'
                                  or substr(session_key,1,10)::date between '2027-02-01' and '2027-02-14';
  delete from public.cal_mentoring where on_date between '2027-01-11' and '2027-01-17'
                                      or on_date between '2027-02-01' and '2027-02-14';
  -- two steps (park under a prefix, then release) so weeks that swap places never collide
  update public.cal_links l set session_key = 'MOVE|' || (substr(l.session_key,1,10)::date + m.shift)::text || substr(l.session_key,11)
    from (values ('2026-12-14'::date,'2026-12-20'::date,21), ('2027-01-04','2027-01-10',-21),
                 ('2027-01-18','2027-01-24',-7), ('2027-01-25','2027-01-31',-7),
                 ('2027-02-15','2027-02-21',-14)) as m(a,b,shift)
   where l.session_key ~ '^\d{4}-\d{2}-\d{2}' and substr(l.session_key,1,10)::date between m.a and m.b;
  update public.cal_links set session_key = substr(session_key,6) where session_key like 'MOVE|%';
  -- W5 learning session: Tue Dec 8 -> Wed Dec 9
  update public.cal_links set session_key = '2026-12-09' || substr(session_key,11)
   where session_key ~ '^2026-12-08'
     and not exists (select 1 from public.cal_links x where x.session_key = '2026-12-09' || substr(public.cal_links.session_key,11));
  update public.cal_mentoring c set on_date = c.on_date + m.shift + 36500
    from (values ('2026-12-14'::date,'2026-12-20'::date,21), ('2027-01-04','2027-01-10',-21),
                 ('2027-01-18','2027-01-24',-7), ('2027-01-25','2027-01-31',-7),
                 ('2027-02-15','2027-02-21',-14)) as m(a,b,shift)
   where c.on_date between m.a and m.b;
  update public.cal_mentoring set on_date = on_date - 36500 where on_date > '2100-01-01';

  -- 2. Week codes in session_trainers and score_sheets.
  --    Dropped: Selling (old W8). Old W10 and W11 are replaced by the new merged W9 criteria, which the
  --    site supplies itself, so a trainer-edited sheet for either is removed (it is in the backup).
  delete from public.session_trainers where session_code = 'W8';
  delete from public.score_sheets where code in ('W8','W10','W11');
  update public.session_trainers set session_code = 'tmp_' || session_code where session_code in ('W6','W7','W9','W12');
  update public.session_trainers set session_code = 'W9' where session_code in ('W10','W11');   -- Sir Benjie + Sir Steve share the merged week
  update public.session_trainers set session_code = case session_code
         when 'tmp_W6' then 'W7' when 'tmp_W7' then 'W6' when 'tmp_W9' then 'W8' when 'tmp_W12' then 'W11' end
   where session_code like 'tmp\_W%';
  update public.score_sheets set code = 'tmp_' || code where code in ('W6','W7','W9','W12');
  update public.score_sheets set code = case code
         when 'tmp_W6' then 'W7' when 'tmp_W7' then 'W6' when 'tmp_W9' then 'W8' when 'tmp_W12' then 'W11' end
   where code like 'tmp\_W%';

  -- trainers' criteria-editing windows (Mon-Sun of each week)
  update public.session_trainers t set week_starts = v.s::date, week_ends = v.e::date
    from (values ('W6','2026-12-14','2026-12-20'), ('W7','2027-01-04','2027-01-10'), ('W8','2027-01-11','2027-01-17'),
                 ('W9','2027-01-18','2027-01-24'), ('W11','2027-02-01','2027-02-07')) as v(code,s,e)
   where t.session_code = v.code;

  -- 3. Week titles and trainers in the modules table (rows keep their codes; W12 goes)
  update public.modules m set week_no = v.wk, title = v.title, trainer = v.trainer
    from (values ('W5', 5, 'Business Model Validation', 'Sir GQ'),
                 ('W6', 6, 'Go-to-Market & Lean Canvas', 'Sir GQ'),
                 ('W7', 7, 'Mid-Program Checkpoint: IP & Finance', 'Doc Jon (IP) · finance trainer to be announced'),
                 ('W8', 8, 'Pitching Skills', 'Sir Dom'),
                 ('W9', 9, 'Technology Roadmapping & FASTRAC Proposal Drafting', 'Sir Benjie · Sir Steve'),
                 ('W10', 10, 'Pre-Demo Day', 'STEP team'),
                 ('W11', 11, 'Demo Day', '')) as v(code, wk, title, trainer)
   where m.code = v.code;
  begin
    delete from public.modules where code = 'W12';
  exception when foreign_key_violation then
    raise notice 'Module W12 is still referenced by saved data and was left in place.';
  end;

  -- 4. Posted assignments and materials, which are keyed by week number / module code, follow their week.
  --    Selling (8) and the old FASTRAC week (11) have none to keep; old Roadmapping (10) becomes Week 9.
  delete from public.assignments where week_no in (8, 11);
  update public.assignments set week_no = week_no + 1000 where week_no in (6,7,9,10,12);
  update public.assignments set week_no = case week_no when 1006 then 7 when 1007 then 6 when 1009 then 8
                                                       when 1010 then 9 when 1012 then 11 end where week_no > 1000;
  delete from public.session_materials where module_code = 'W8';     -- Selling materials (in the backup)
  update public.session_materials set module_code = 'tmp_' || module_code where module_code in ('W6','W7','W9','W10','W11','W12');
  update public.session_materials set week_no = case module_code
         when 'tmp_W6' then 7 when 'tmp_W7' then 6 when 'tmp_W9' then 8 when 'tmp_W10' then 9 when 'tmp_W11' then 9 when 'tmp_W12' then 11 end,
         module_code = case module_code
         when 'tmp_W6' then 'W7' when 'tmp_W7' then 'W6' when 'tmp_W9' then 'W8' when 'tmp_W10' then 'W9' when 'tmp_W11' then 'W9' when 'tmp_W12' then 'W11' end
   where module_code like 'tmp\_W%';

  create table backup.schedule_renumber_2026_12_done (done_at timestamptz default now());
  insert into backup.schedule_renumber_2026_12_done default values;
  alter table backup.cal_links_2026_12 enable row level security;
  alter table backup.cal_mentoring_2026_12 enable row level security;
  alter table backup.session_trainers_2026_12 enable row level security;
  alter table backup.score_sheets_2026_12 enable row level security;
  alter table backup.modules_2026_12 enable row level security;
  alter table backup.assignments_2026_12 enable row level security;
  alter table backup.session_materials_2026_12 enable row level security;
  alter table backup.schedule_renumber_2026_12_done enable row level security;
end $$;

notify pgrst, 'reload schema';

-- check 1: the new weeks as the database now has them
select code, week_no, title, trainer from public.modules where week_no >= 5 order by week_no;
-- check 2: trainers and their editing windows
select session_code, trainer_email, week_starts, week_ends from public.session_trainers
 where session_code in ('W5','W6','W7','W8','W9','W10','W11') order by length(session_code), session_code;
-- check 3: saved links and mentoring dates from Dec 7 onward
select 'link' as what, session_key as item, '' as extra from public.cal_links where session_key >= '2026-12-07'
union all select 'mentoring', on_date::text, team_id from public.cal_mentoring where on_date >= '2026-12-07'
order by 1, 2;
-- check 4: anything saved against the old future week codes in the report tables (should be empty)
select 'panel_reports' as tbl, session_code as code, count(*) from public.panel_reports where session_code in ('W6','W7','W8','W9','W10','W11','W12') group by 2
union all select 'panel_sheets', session_code, count(*) from public.panel_sheets where session_code in ('W6','W7','W8','W9','W10','W11','W12') group by 2
union all select 'mentor_reports', week_code, count(*) from public.mentor_reports where week_code in ('W6','W7','W8','W9','W10','W11','W12') group by 2
union all select 'submissions', module_code, count(*) from public.submissions where module_code in ('W6','W7','W8','W9','W10','W11','W12') group by 2;
