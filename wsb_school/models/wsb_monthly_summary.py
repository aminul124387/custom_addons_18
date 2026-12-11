# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class WsbMonthlySummary(models.Model):
    _name = 'wsb.monthly.summary'
    _description = 'WSB Monthly Summary'
    _rec_name = 'display_name'
    _order = 'year desc, month desc, teacher_id'

    # ── Key Fields ────────────────────────────────────────────────────────────
    teacher_id = fields.Many2one('wsb.teacher', 'Teacher', required=True,
                                  index=True, ondelete='cascade')
    category = fields.Selection(related='teacher_id.category',
                                 string='Category', store=True)
    sequence = fields.Integer('Sequence', default=10)
    month = fields.Selection([
        ('01', 'January'), ('02', 'February'), ('03', 'March'),
        ('04', 'April'), ('05', 'May'), ('06', 'June'),
        ('07', 'July'), ('08', 'August'), ('09', 'September'),
        ('10', 'October'), ('11', 'November'), ('12', 'December'),
    ], 'Month', required=True)
    year = fields.Integer('Year', required=True,
                           default=lambda self: fields.Date.today().year)
    month_year_label = fields.Char('Period', compute='_compute_label',
                                    store=True)
    display_name = fields.Char(compute='_compute_display_name', store=True)

    # ── Score Columns (mirroring spreadsheet A%, I%, D%, S%, Composite%) ─────
    attendance_pct = fields.Float('A %', digits=(5, 1), default=0.0,
                                   help='Attendance / Arrival %')
    involvement_pct = fields.Float('I %', digits=(5, 1), default=0.0,
                                    help='Involvement %')
    development_pct = fields.Float('D %', digits=(5, 1), default=0.0,
                                    help='Development %')
    student_outcome_pct = fields.Float('S %', digits=(5, 1), default=0.0,
                                        help='Student Outcome %')
    composite_pct = fields.Float('Composite %', digits=(5, 1), default=0.0,
                                  compute='_compute_composite', store=True)

    # ── Flag ──────────────────────────────────────────────────────────────────
    flag = fields.Selection([
        ('ok', 'OK'),
        ('needs_attention', 'Needs Attention'),
        ('critical', 'Critical'),
    ], 'Flag', compute='_compute_flag', store=True)

    # ── Working Days / Observations ───────────────────────────────────────────
    working_days = fields.Integer('Working Days', default=21)
    days_present = fields.Integer('Days Present', default=0)
    days_absent = fields.Integer('Days Absent', default=0)
    observation_count = fields.Integer('# Observations',
                                        compute='_compute_obs_count',
                                        store=True)

    notes = fields.Text('Notes')

    # ── SQL Constraint ────────────────────────────────────────────────────────
    _sql_constraints = [
        ('unique_teacher_month_year',
         'UNIQUE(teacher_id, month, year)',
         'Monthly summary for this teacher / period already exists.'),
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

    @api.depends('attendance_pct', 'involvement_pct',
                 'development_pct', 'student_outcome_pct')
    def _compute_composite(self):
        for r in self:
            scores = [s for s in [
                r.attendance_pct, r.involvement_pct,
                r.development_pct, r.student_outcome_pct,
            ] if s > 0]
            r.composite_pct = (sum(scores) / len(scores)) if scores else 0.0

    @api.depends('composite_pct', 'attendance_pct')
    def _compute_flag(self):
        for r in self:
            if r.composite_pct < 20.0:
                r.flag = 'needs_attention'
            elif r.composite_pct < 50.0:
                r.flag = 'critical'
            else:
                r.flag = 'ok'

    @api.depends('teacher_id', 'month', 'year')
    def _compute_obs_count(self):
        for r in self:
            r.observation_count = self.env[
                'wsb.classroom.observation'].search_count([
                ('teacher_observed_id', '=', r.teacher_id.id),
                ('month', 'like', '%s' % r.month_year_label),
            ])

    # ── Auto-populate from performance lines ─────────────────────────────────
    def action_recompute_from_performance(self):
        for r in self:
            perf = self.env['wsb.teacher.performance.line'].search([
                ('teacher_id', '=', r.teacher_id.id),
                ('month', '=', r.month),
                ('year', '=', r.year),
            ], limit=1)
            if perf:
                r.attendance_pct = perf.score_pct
