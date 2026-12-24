from kavenegar import *
from django.conf import settings
from celery import shared_task
import logging


LOGGER = logging.getLogger()


# send OTP sms (needs template)
@shared_task(expires=settings.OTP_TTL, ignore_result=True, max_retries=1)
def send_otp_sms(phone_number: str, code: str) -> None:
    api = KavenegarAPI(settings.KAVENEGAR_APIKEY)
    params = {
        'receptor': phone_number,
        'template': settings.KAVENEGAR_OTP_TEMPLATENAME,
        'token': code,
        'type': 'sms',  # sms vs call
    }
    api.verify_lookup(params=params)


@shared_task
def send_verify_order_sms(phone_number, order_id):
    try:
        api = KavenegarAPI(settings.KAVENEGAR_APIKEY)
        params = {
            'receptor': phone_number,
            'template': settings.KAVENEGAR_VERIFYORDER_TEMPLATENAME,
            'token': order_id,
            'type': 'sms',  # sms vs call
        }
        response = api.verify_lookup(params=params)
        return {'status': True, 'message': f'Verify order sms sent successfully to {response[0]["receptor"]}'}
    except (APIException, HTTPException) as e:
        exception_name = type(e).__name__
        exception_message = e.args[0].decode()
        LOGGER.error(f"{exception_name} Verify order sms {phone_number}: {exception_message}")
        return {'status': False, 'message': f'Verify order sms {exception_name} error : {exception_message}'}
