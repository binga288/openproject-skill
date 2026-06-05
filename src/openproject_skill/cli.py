"""CLI entry point — registers all click commands."""

from __future__ import annotations

import sys

import click

from openproject_skill.client import OpenProjectError


class OpenProjectCLI(click.MultiCommand):
    """Lazy-loading multi-command CLI that collects commands from all modules."""

    _commands: dict[str, click.Command] | None = None

    def _load_commands(self) -> dict[str, click.Command]:
        if self._commands is not None:
            return self._commands

        from openproject_skill.commands.work_packages import (
            wp_create, wp_delete, wp_list, wp_read, wp_update,
        )
        from openproject_skill.commands.projects import (
            project_create, project_list, project_read,
        )
        from openproject_skill.commands.comments import comment_add, comment_list
        from openproject_skill.commands.attachments import (
            attachment_add, attachment_delete, attachment_list,
        )
        from openproject_skill.commands.time_entries import (
            time_create, time_delete, time_list, time_update,
        )
        from openproject_skill.commands.users import (
            user_create, user_delete, user_list, user_me, user_read, user_update,
        )
        from openproject_skill.commands.statuses import (
            category_list, member_list, priority_list, status_list, type_list, version_list,
        )
        from openproject_skill.commands.notifications import (
            notification_list, notification_mark_read, notification_mark_unread, notification_read,
        )
        from openproject_skill.commands.relations import (
            relation_create, relation_delete, relation_list, relation_read, relation_update,
        )
        from openproject_skill.commands.watchers import (
            watcher_add, watcher_available, watcher_list, watcher_remove,
        )
        from openproject_skill.commands.groups import (
            group_create, group_delete, group_list, group_read, group_update,
        )
        from openproject_skill.commands.news import (
            news_create, news_delete, news_list, news_read, news_update,
        )
        from openproject_skill.commands.wiki import (
            wiki_attachment_add, wiki_attachment_list, wiki_read,
        )
        from openproject_skill.commands.documents import (
            document_list, document_read, document_update,
        )
        from openproject_skill.commands.revisions import revision_list_by_wp, revision_read
        from openproject_skill.commands.misc import (
            action_list, action_read,
            budget_list, budget_read,
            capability_global, capability_list,
            config_read, project_config_read,
            custom_action_execute, custom_action_read,
            custom_field_item_branch, custom_field_item_read, custom_field_items,
            custom_option_read,
            day_read, days_list,
            help_text_list, help_text_read,
            meeting_attachment_add, meeting_attachment_list, meeting_read,
            my_preferences_read, my_preferences_update,
            non_working_day_read, non_working_days_list,
            oauth_app_read, oauth_credentials_read,
            placeholder_user_create, placeholder_user_delete, placeholder_user_list,
            placeholder_user_read, placeholder_user_update,
            portfolio_delete, portfolio_list, portfolio_read, portfolio_update,
            post_attachment_list, post_read,
            program_delete, program_list, program_read, program_update,
            project_phase_definition_list, project_phase_definition_read, project_phase_read,
            project_status_read,
            reminder_create, reminder_delete, reminder_list, reminder_update,
            render_markdown, render_plain,
            week_day_read, week_days_list,
        )

        cmds: list[click.Command] = [
            # Work packages
            wp_list, wp_create, wp_read, wp_update, wp_delete,
            # Projects
            project_list, project_read, project_create,
            # Comments
            comment_list, comment_add,
            # Attachments
            attachment_list, attachment_add, attachment_delete,
            # Time entries
            time_list, time_create, time_update, time_delete,
            # Users
            user_list, user_read, user_me, user_create, user_update, user_delete,
            # Statuses / reference data
            status_list, type_list, priority_list, member_list, version_list, category_list,
            # Notifications
            notification_list, notification_read, notification_mark_read, notification_mark_unread,
            # Relations
            relation_list, relation_read, relation_create, relation_update, relation_delete,
            # Watchers
            watcher_list, watcher_add, watcher_remove, watcher_available,
            # Groups
            group_list, group_read, group_create, group_update, group_delete,
            # News
            news_list, news_read, news_create, news_update, news_delete,
            # Wiki
            wiki_read, wiki_attachment_list, wiki_attachment_add,
            # Documents
            document_list, document_read, document_update,
            # Revisions
            revision_read, revision_list_by_wp,
            # Config
            config_read, project_config_read,
            # Render
            render_markdown, render_plain,
            # Posts
            post_read, post_attachment_list,
            # Reminders
            reminder_list, reminder_create, reminder_update, reminder_delete,
            # Days
            day_read, days_list, non_working_days_list, non_working_day_read, week_days_list, week_day_read,
            # Project statuses
            project_status_read,
            # Project phases (Enterprise)
            project_phase_definition_list, project_phase_definition_read, project_phase_read,
            # Portfolios (Enterprise)
            portfolio_list, portfolio_read, portfolio_update, portfolio_delete,
            # Programs (Enterprise)
            program_list, program_read, program_update, program_delete,
            # Placeholder users (Enterprise)
            placeholder_user_list, placeholder_user_read, placeholder_user_create,
            placeholder_user_update, placeholder_user_delete,
            # Budgets (Enterprise)
            budget_list, budget_read,
            # Meetings (Enterprise)
            meeting_read, meeting_attachment_list, meeting_attachment_add,
            # OAuth
            oauth_app_read, oauth_credentials_read,
            # Help texts
            help_text_list, help_text_read,
            # Custom fields
            custom_field_items, custom_field_item_read, custom_field_item_branch, custom_option_read,
            # Custom actions
            custom_action_read, custom_action_execute,
            # Capabilities & actions
            capability_list, capability_global, action_list, action_read,
            # My preferences
            my_preferences_read, my_preferences_update,
        ]

        self._commands = {cmd.name: cmd for cmd in cmds}
        return self._commands

    def list_commands(self, ctx: click.Context) -> list[str]:
        return sorted(self._load_commands().keys())

    def get_command(self, ctx: click.Context, cmd_name: str) -> click.Command | None:
        return self._load_commands().get(cmd_name)


@click.command(cls=OpenProjectCLI, help="OpenProject CLI — manage projects, work packages, and more via API v3.")
def main() -> None:
    pass


def cli() -> None:
    """Wrapper that catches OpenProjectError for clean output."""
    try:
        main(standalone_mode=False)
    except OpenProjectError as e:
        code = f" ({e.status_code})" if e.status_code else ""
        click.echo(f"ERROR{code}: {e}", err=True)
        sys.exit(1)
    except SystemExit:
        raise
    except Exception as e:
        click.echo(f"ERROR: {e}", err=True)
        sys.exit(1)
