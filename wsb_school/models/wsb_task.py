# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class WsbTask(models.Model):
    _name = 'wsb.task'
    _description = 'WSB Student Task'
    _inherit = ['mail.thread']
    _rec_name = 'task_title'
    _order = 'learning_plan_id, week, id'

    # ── Parent ────────────────────────────────────────────────────────────────
    learning_plan_id = fields.Many2one('wsb.learning.plan', 'Learning Plan',
                                        required=True, ondelete='cascade',
                                        index=True)
    student_id = fields.Many2one(related='learning_plan_id.student_id',
                                  store=True, string='Student')
    hrt_id = fields.Many2one(related='learning_plan_id.hrt_id',
                              store=True, string='HRT')

    # ── Task Info ─────────────────────────────────────────────────────────────
    task_number = fields.Integer('Task #', default=1)
    week = fields.Selection([
        ('week1', 'Week 1'), ('week2', 'Week 2'),
        ('week3', 'Week 3'), ('week4', 'Week 4'),
        ('week5', 'Week 5'),
    ], 'Week', default='week1')
    subject_id = fields.Many2one('wsb.subject', 'Subject')
    task_category = fields.Selection([
        ('lesson_task', 'Lesson Task'),
        ('assessment', 'Assessment'),
        ('project', 'Project'),
        ('homework', 'Homework'),
        ('revision', 'Revision'),
        ('enrichment', 'Enrichment'),
    ], 'Task Category', default='lesson_task')
    task_subtype = fields.Selection([
        ('video', 'Video'),
        ('worksheet', 'Worksheet'),
        ('quiz', 'Quiz'),
        ('reading', 'Reading'),
        ('writing', 'Writing'),
        ('activity', 'Activity'),
        ('presentation', 'Presentation'),
        ('experiment', 'Experiment'),
        ('other', 'Other'),
    ], 'Task Subtype', default='video')
    task_title = fields.Char('Task Title', required=True)
    resource_link_1 = fields.Char('Resource Link 1')
    resource_link_2 = fields.Char('Resource Link 2')

    # ── Dates ─────────────────────────────────────────────────────────────────
    date_assigned = fields.Date('Date Assigned', default=fields.Date.today)
    due_date = fields.Date('Due Date')
    date_completed = fields.Date('Date Completed')

    # ── Student Status ────────────────────────────────────────────────────────
    student_status = fields.Selection([
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('submitted', 'Submitted'),
        ('completed', 'Completed'),
        ('overdue', 'Overdue'),
        ('not_attempted', 'Not Attempted'),
    ], 'Student Status', default='assigned', tracking=True)

    # ── Outcome / Mastery ─────────────────────────────────────────────────────
    outcome = fields.Selection([
        ('mastered', 'Mastered (M)'),
        ('developing', 'Developing (D)'),
        ('not_proficient', 'Not Proficient (NP)'),
        ('not_yet', 'Not Yet (NY)'),
        ('revisit', 'Revisit (R)'),
    ], 'Outcome', default='not_yet', tracking=True)

    # ── Help ──────────────────────────────────────────────────────────────────
    help_required = fields.Boolean('Help Required', default=False,
                                    tracking=True)
    helped_by = fields.Char('Helped By')
    peer_name = fields.Char('Peer Name')
    peer_grade = fields.Char('Peer Grade')

    # ── HRT Check ─────────────────────────────────────────────────────────────
    hrt_checked = fields.Boolean('HRT Checked', default=False)
    hrt_comment = fields.Text('HRT Comment')

    # ── Points ────────────────────────────────────────────────────────────────
    points_awarded = fields.Integer('Points Awarded', default=0)

    # ── Auto-complete date ────────────────────────────────────────────────────
    @api.onchange('student_status')
    def _onchange_student_status(self):
        if self.student_status == 'completed' and not self.date_completed:
            self.date_completed = fields.Date.today()
