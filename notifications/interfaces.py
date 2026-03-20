from abc import ABC, abstractmethod


class EmailSenderInterface(ABC):

    @abstractmethod
    async def send_activation_email(self, email: str, activation_link: str) -> None:
        """
        Asynchronously send an account activation email.

        Args:
            email (str): The recipient's email address.
            activation_link (str): The activation link to include in the email.
        """
        pass

    @abstractmethod
    async def send_activation_complete_email(self, email: str, login_link: str) -> None:
        """
        Asynchronously send an email confirming that the account has been activated.

        Args:
            email (str): The recipient's email address.
            login_link (str): The login link to include in the email.
        """
        pass

    @abstractmethod
    async def send_password_reset_email(self, email: str, reset_link: str) -> None:
        """
        Asynchronously send a password reset request email.

        Args:
            email (str): The recipient's email address.
            reset_link (str): The password reset link to include in the email.
        """
        pass

    @abstractmethod
    async def send_password_reset_complete_email(self, email: str, login_link: str) -> None:
        """
        Asynchronously send an email confirming that the password has been reset.

        Args:
            email (str): The recipient's email address.
            login_link (str): The login link to include in the email.
        """
        pass

    @abstractmethod
    async def send_comment_like_notification_email(
            self,
            email: str,
            comment_content: str,
            movie_name: str,
            login_link: str) -> None:
        """
        Asynchronously send an email notifying about comment like.

        Args:
            email (str): The recipient's email address.
            comment_content (str): The recipient's comment, that was liked.
            movie_name (str): The movie's name, that was commented.
            login_link (str): The login link to include in the email.
        """
        pass

    @abstractmethod
    async def send_comment_reply_notification_email(
            self,
            email: str,
            comment_content: str,
            reply_content: str,
            movie_name: str,
            login_link: str) -> None:
        """
        Asynchronously send an email notifying about comment reply.

        Args:
            email (str): The recipient's email address.
            comment_content (str): The recipient's comment, that received a reply.
            reply_content (str): Teh content of the reply.
            movie_name (str): The movie's name, that was commented.
            login_link (str): The login link to include in the email.
        """
        pass
