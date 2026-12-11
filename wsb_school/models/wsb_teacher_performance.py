# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import date


# ── Day Status Choices ────────────────────────────────────────────────────────
DAY_STATUS = [
    ('', '—'),
    ('P', 'P – Present / On-time'),
    ('D', 'D – Delayed'),
    ('Y', 'Y – Early Leave'),
    ('L', 'L – Late'),
    ('P_prt', 'P(prt) – Partial'),
    ('A', 'A – Absent'),
    ('N', 'N – National Holiday'),
    ('EL', 'EL – Earned Leave'),
    ('H', 'H – Holiday'),
    ('NA', 'NA – Not Applicable'),
]


class WsbTeacherPerformanceLine(models.Model):
    """One row per teacher per month — tracks daily arrival status."""
    _name = 'wsb.teacher.performance.line'
    _description = 'WSB Teacher Performance Line (Monthly)'
    _rec_name = 'display_name'
    _order = 'year desc, month desc, sequence'

    display_name = fields.Char(compute='_compute_display_name', store=True)

    # ── Identifiers ───────────────────────────────────────────────────────────
    sequence = fields.Integer('Seq #', default=1)
    teacher_id = fields.Many2one('wsb.teacher', 'Teacher', required=True,
                                  ondelete='cascade', index=True)
    category = fields.Selection(related='teacher_id.category',
                                 string='Category', store=True)

    # ✅ RELATIONS
    student_ids = fields.One2many('wsb.student', 'hrt_id')
    observation_ids = fields.One2many('wsb.classroom.observation', 'teacher_observed_id')

    # ✅ COUNT FIELDS
    student_count = fields.Integer(compute='_compute_counts')
    observation_count = fields.Integer(compute='_compute_counts')

    # ✅ COMPUTE COUNTS
    @api.depends('student_ids', 'observation_ids')
    def _compute_counts(self):
        for rec in self:
            rec.student_count = len(rec.student_ids)
            rec.observation_count = len(rec.observation_ids)

    # ✅ ACTION: OPEN STUDENTS
    def action_open_students(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Students',
            'res_model': 'wsb.student',
            'view_mode': 'list,form',
            'domain': [('hrt_id', '=', self.id)],
        }

    # ✅ ACTION: OPEN OBSERVATIONS
    def action_open_observations(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Observations',
            'res_model': 'wsb.classroom.observation',
            'view_mode': 'list,form',
            'domain': [('teacher_observed_id', '=', self.id)],
        }

    month = fields.Selection([
        ('01', 'January'), ('02', 'February'), ('03', 'March'),
        ('04', 'April'), ('05', 'May'), ('06', 'June'),
        ('07', 'July'), ('08', 'August'), ('09', 'September'),
        ('10', 'October'), ('11', 'November'), ('12', 'December'),
    ], 'Month', required=True,
        default=lambda self: str(date.today().month).zfill(2))
    year = fields.Integer('Year', required=True,
                           default=lambda self: date.today().year)
    month_year_label = fields.Char('Period', compute='_compute_label',
                                    store=True)
    working_days = fields.Integer('Working Days (Sun–Thu)', default=21)

    # ── Daily Status — Week 1 (days 1–5) ─────────────────────────────────────
    d01 = fields.Selection(DAY_STATUS, 'Day 1', default='')
    d02 = fields.Selection(DAY_STATUS, 'Day 2', default='')
    d03 = fields.Selection(DAY_STATUS, 'Day 3', default='')
    d04 = fields.Selection(DAY_STATUS, 'Day 4', default='')
    d05 = fields.Selection(DAY_STATUS, 'Day 5', default='')
    # Week 2
    d06 = fields.Selection(DAY_STATUS, 'Day 6', default='')
    d07 = fields.Selection(DAY_STATUS, 'Day 7', default='')
    d08 = fields.Selection(DAY_STATUS, 'Day 8', default='')
    d09 = fields.Selection(DAY_STATUS, 'Day 9', default='')
    d10 = fields.Selection(DAY_STATUS, 'Day 10', default='')
    # Week 3
    d11 = fields.Selection(DAY_STATUS, 'Day 11', default='')
    d12 = fields.Selection(DAY_STATUS, 'Day 12', default='')
    d13 = fields.Selection(DAY_STATUS, 'Day 13', default='')
    d14 = fields.Selection(DAY_STATUS, 'Day 14', default='')
    d15 = fields.Selection(DAY_STATUS, 'Day 15', default='')
    # Week 4
    d16 = fields.Selection(DAY_STATUS, 'Day 16', default='')
    d17 = fields.Selection(DAY_STATUS, 'Day 17', default='')
    d18 = fields.Selection(DAY_STATUS, 'Day 18', default='')
    d19 = fields.Selection(DAY_STATUS, 'Day 19', default='')
    d20 = fields.Selection(DAY_STATUS, 'Day 20', default='')
    # Week 5
    d21 = fields.Selection(DAY_STATUS, 'Day 21', default='')
    d22 = fields.Selection(DAY_STATUS, 'Day 22', default='')
    d23 = fields.Selection(DAY_STATUS, 'Day 23', default='')

    # ── Day Date Labels (optional override) ───────────────────────────────────
    day_labels = fields.Text('Day Date Labels (JSON)',
                              help='JSON array of date strings for columns')

    # ── Summary Counts ────────────────────────────────────────────────────────
    count_p = fields.Integer('P/D/Y', compute='_compute_summary', store=True,
                               help='Present / Delayed / Early-leave')
    count_lp = fields.Integer('L/P(prt)', compute='_compute_summary',
                               store=True, help='Late / Partial')
    count_a = fields.Integer('A/N', compute='_compute_summary', store=True,
                              help='Absent / National Holiday')
    count_el = fields.Integer('EL', compute='_compute_summary', store=True,
                               help='Earned Leave')
    count_h = fields.Integer('H', compute='_compute_summary', store=True,
                              help='Holiday')
    count_na = fields.Integer('NA', compute='_compute_summary', store=True,
                               help='Not Applicable')
    score_pct = fields.Float('Score %', compute='_compute_score',
                              store=True, digits=(5, 1))

    notes = fields.Text('Notes')

    # ── SQL Constraint ────────────────────────────────────────────────────────
    _sql_constraints = [
        ('unique_teacher_month_year',
         'UNIQUE(teacher_id, month, year)',
         'Performance record for this teacher/month/year already exists.'),
    ]

    # ── Computes ──────────────────────────────────────────────────────────────
    @api.depends('month', 'year')
    def _compute_label(self):
        month_map = {
            '01': 'January', '02': 'February', '03': 'March',
            '04': 'April', '05': 'May', '06': 'June',
            '07': 'July', '08': 'August', '09': 'September',
            '10': 'October', '11': 'November', '12': 'December',
        }
        for r in self:
            r.month_year_label = '%s %s' % (
                month_map.get(r.month, ''), r.year)

    @api.depends('teacher_id', 'month_year_label')
    def _compute_display_name(self):
        for r in self:
            r.display_name = '%s — %s' % (
                r.teacher_id.name or '', r.month_year_label or '')

    def _get_all_days(self):
        return [
            self.d01, self.d02, self.d03, self.d04, self.d05,
            self.d06, self.d07, self.d08, self.d09, self.d10,
            self.d11, self.d12, self.d13, self.d14, self.d15,
            self.d16, self.d17, self.d18, self.d19, self.d20,
            self.d21, self.d22, self.d23,
        ]

    @api.depends('d01', 'd02', 'd03', 'd04', 'd05',
                 'd06', 'd07', 'd08', 'd09', 'd10',
                 'd11', 'd12', 'd13', 'd14', 'd15',
                 'd16', 'd17', 'd18', 'd19', 'd20',
                 'd21', 'd22', 'd23')
    def _compute_summary(self):
        for r in self:
            days = r._get_all_days()
            r.count_p = sum(1 for d in days if d in ('P', 'D', 'Y'))
            r.count_lp = sum(1 for d in days if d in ('L', 'P_prt'))
            r.count_a = sum(1 for d in days if d in ('A', 'N'))
            r.count_el = sum(1 for d in days if d == 'EL')
            r.count_h = sum(1 for d in days if d == 'H')
            r.count_na = sum(1 for d in days if d == 'NA')

    @api.depends('count_p', 'count_lp', 'count_a', 'working_days')
    def _compute_score(self):
        for r in self:
            effective = r.working_days - r.count_h - r.count_na - r.count_el
            if effective > 0:
                r.score_pct = (r.count_p / effective) * 100.0
            else:
                r.score_pct = 100.0
