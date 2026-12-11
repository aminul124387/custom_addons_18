# -*- coding: utf-8 -*-
from odoo import models, fields, api
from datetime import date


class WsbLearningPlan(models.Model):
    _name = 'wsb.learning.plan'
    _description = 'WSB Personalized Learning Plan'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'display_name'

    # ✅ BASIC INFO
    student_id = fields.Many2one('wsb.student', required=True)
    grade = fields.Selection(related='student_id.grade', store=True)
    hrt_id = fields.Many2one(related='student_id.hrt_id', store=True)

    month = fields.Selection([
        ('01', 'January'), ('02', 'February'), ('03', 'March'),
        ('04', 'April'), ('05', 'May'), ('06', 'June'),
        ('07', 'July'), ('08', 'August'), ('09', 'September'),
        ('10', 'October'), ('11', 'November'), ('12', 'December'),
    ], required=True, default=lambda self: str(date.today().month).zfill(2))

    year = fields.Integer(default=lambda self: date.today().year)

    month_year_label = fields.Char(compute='_compute_label', store=True)
    display_name = fields.Char(compute='_compute_display_name', store=True)

    # ✅ RELATION
    task_ids = fields.One2many('wsb.task', 'learning_plan_id')

    # ✅ TASK STATS
    task_total = fields.Integer(compute='_compute_task_stats', store=True)
    task_completed = fields.Integer(compute='_compute_task_stats', store=True)
    task_completion_pct = fields.Float(compute='_compute_task_stats', store=True)

    # ✅ MASTERY
    mastery_m = fields.Integer(default=0)
    mastery_d = fields.Integer(default=0)
    mastery_np = fields.Integer(default=0)
    mastery_ny = fields.Integer(default=0)
    mastery_r = fields.Integer(default=0)

    # ✅ HELP
    help_raised = fields.Integer(compute='_compute_help_flags', store=True)
    help_resolved = fields.Integer(compute='_compute_help_flags', store=True)

    mentoring_sessions = fields.Integer(default=0)

    # ✅ POINTS
    points_month = fields.Integer(default=0)
    points_ytd = fields.Integer(default=0)

    # ✅ NOTES
    hrt_narrative = fields.Text()

    # ✅ STATE
    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('closed', 'Closed')
    ], default='draft')

    # ✅ COMPUTES
    @api.depends('month', 'year')
    def _compute_label(self):
        for r in self:
            r.month_year_label = f"{r.month}/{r.year}"

    @api.depends('student_id', 'month_year_label')
    def _compute_display_name(self):
        for r in self:
            r.display_name = f"{r.student_id.name} - {r.month_year_label}"

    @api.depends('task_ids.student_status')
    def _compute_task_stats(self):
        for r in self:
            total = len(r.task_ids)
            completed = len(r.task_ids.filtered(lambda t: t.student_status == 'completed'))
            r.task_total = total
            r.task_completed = completed
            r.task_completion_pct = (completed / total * 100) if total else 0

    @api.depends('task_ids.help_required', 'task_ids.helped_by')
    def _compute_help_flags(self):
        for r in self:
            r.help_raised = len(r.task_ids.filtered(lambda t: t.help_required))
            r.help_resolved = len(r.task_ids.filtered(lambda t: t.help_required and t.helped_by))

    # ✅ ACTIONS
    def action_activate(self):
        self.state = 'active'

    def action_close(self):
        self.state = 'closed'