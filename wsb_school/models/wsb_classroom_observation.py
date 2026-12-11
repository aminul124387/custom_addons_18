# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class WsbClassroomObservation(models.Model):
    _name = 'wsb.classroom.observation'
    _description = 'WSB Classroom Observation Log'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'display_name'
    _order = 'date desc'

    display_name = fields.Char(compute='_compute_display_name', store=True)
    sequence = fields.Integer('Seq #', default=1)

    # ── Observation Details ───────────────────────────────────────────────────
    date = fields.Date('Date', required=True, default=fields.Date.today,
                        tracking=True)
    month = fields.Char('Month', compute='_compute_month', store=True)
    observer_id = fields.Many2one('wsb.teacher', 'Observer', required=True,
                                   tracking=True)
    teacher_observed_id = fields.Many2one('wsb.teacher', 'Teacher Observed',
                                           required=True, tracking=True)
    subject_topic = fields.Char('Subject / Topic')
    class_grade = fields.Char('Class / Grade')

    # ── Observations ──────────────────────────────────────────────────────────
    strengths_noted = fields.Text('Strengths Noted')
    areas_to_develop = fields.Text('Areas to Develop')
    action_item = fields.Text('Action Item')
    follow_up_date = fields.Date('Follow-up Date')
    follow_up_done = fields.Boolean('Follow-up Done', default=False,
                                     tracking=True)

    # ── Rating ────────────────────────────────────────────────────────────────
    rating = fields.Selection([
        ('excellent', 'Excellent'),
        ('good', 'Good'),
        ('satisfactory', 'Satisfactory'),
        ('needs_improvement', 'Needs Improvement'),
    ], 'Overall Rating', tracking=True)

    notes = fields.Text('Additional Notes')

    # ── Privacy Note ──────────────────────────────────────────────────────────
    privacy_note = fields.Char(
        default='For developmental feedback — not surveillance.',
        readonly=True)

    @api.depends('date', 'teacher_observed_id')
    def _compute_display_name(self):
        for r in self:
            r.display_name = 'Obs: %s — %s' % (
                r.teacher_observed_id.name or '',
                r.date or '')

    @api.depends('date')
    def _compute_month(self):
        month_map = {
            1: 'January', 2: 'February', 3: 'March', 4: 'April',
            5: 'May', 6: 'June', 7: 'July', 8: 'August',
            9: 'September', 10: 'October', 11: 'November', 12: 'December',
        }
        for r in self:
            if r.date:
                r.month = month_map.get(r.date.month, '')
            else:
                r.month = ''
