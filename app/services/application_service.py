from sqlalchemy.ext.asyncio import AsyncSession
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from sqlalchemy import select
import smtplib
from email.mime.text import MIMEText
from email.message import EmailMessage

from app.models.pydantic.chat_pydantic import AdminPayload
from app.utils import validators
from app.models.db.application_model import Application
# from app.services.chat_service import ChatService

load_dotenv()

application_details = {}

class ApplicationService:

    required_fields = ['name', 'email', 'company', 'job_role', 'experience']
    def __init__(self, db : AsyncSession):
        self.db = db
        self.llm_service = ChatOpenAI(model = 'gpt-4o-mini')
        self.is_completed = False

    def start_application(self, session_id : str):
        application_details.update({
            session_id : {
                "name": None,
                "email": None,
                "company": None,
                "job_role": None,
                "experience": None,
                "state" : "APPLICATION_STARTED"
            }
        })
        return "Sure! Let's get started with your job application. May I know your name? Just provide your name alone as a reply, nothing else please!"

    async def handle_applicatoon(self, chat_data : AdminPayload):
        global application_details
        message = chat_data.query.strip().lower()
        session_id = chat_data.session_id

        response = self.intent_classifier(message = message)

        if response == 'EXIT':
            application_details[session_id]["state"] = 'APPLICATION_CANCELLED'
            application_details.pop(session_id, None)
            return "Your booking has been canceled. Let me know if you'd like to start over."
        
        if response == 'EDIT':
            return self.handle_edit_request(message, session_id)
        
        if response == 'VIEW':
            result = await self.db.execute(select(Application).where(Application.session_id == session_id))
            application = result.scalar_one_or_none()
            current_application = application_details.get(session_id)
            if application:
                return self._build_completed_summary(application)
            elif current_application:
                return self._build_view_summary(current_application)
            else:
                return "It seems you haven't completed a booking yet."
        
        application = application_details.get(session_id)

        if not application:
            result = await self.db.execute(select(Application).where(Application.session_id == session_id))
            applied = result.scalar_one_or_none()
            if applied:
                return "You’ve already completed a job application. You may not submit another one"
            return self.start_application(session_id)
        
        state = application.get("state")

        if state == "AWAITING_CONFIRMATION":
            return await self._handle_confirmation(session_id, message)
        
        next_field = self.get_missing_field(application)

        if next_field:
            if self._try_update_field(session_id, next_field, message):
                updated_booking = application_details.get(session_id)
                next_field = self.get_missing_field(updated_booking)
                if next_field:
                    return f"Great! May I know your {next_field.replace('_', ' ')}? Please just provide your {next_field.replace('_', ' ')} as a reply, nothing else!"
                else:
                    application_details[session_id]["state"] = 'AWAITING_CONFIRMATION'
                    return self._build_summary(session_id)
            else:
                if next_field == "email":
                    return ("Please provide a valid email.\n\n\n"
                            "Please just provide the email alone \n\n\n"
                            "You can say: \n\n"
                            "abc@xyz.com")
                
                elif next_field == "company":
                    return """Please provide a valid company!\n\n
                            you can choose from the following list of companies:\n\n
                            ['tcs', 'cognizant', 'zoho', 'amazon', 'hcl', 'ibm', 'dxc', 'mahindra', 'tech mahindra', 'techmahindra', 'capgemini',
                           'hexaware', 'oracle', 'virtusa', 'atos', 'dell', 'mphasis', 'freshworks', 'hps', 'kissflow', 'infosys', 'wipro',
                           'lnt', 'l&t', 'ltts', 'lt', 'thoughtworks', 'altimetrik', 'photon', 'intellectdesign', 'ltimidntree', 'walmart',
                           'trimble', '3iinfotech', '3i-infotech', 'ideas2it', 'incedoinc', 'chargebee', 'xoriant', 'logitech', 'aziro', 'borngroup'
                           'hindujatech', 'inspirisys', 'birlasoft', 'spiderindia', 'way2smile', 'teamtweaks', 'pyramidionsolutions', 'happyfox',
                           'fourkites', 'contus', 'ramco', 'softsuave']"""
                elif next_field == "job_role":
                    return f"""{message} is not a valid job role, please enter a valid job role like 'Software Engineer' etc"""
                elif next_field == "experience":
                    return f"{message} is not a valid experience, say something like 'fresher' or '2 years'"
                
                return f"Please provide a valid {next_field.replace('_', ' ')}."
        else:
            application_details[session_id]["state"] = 'AWAITING_CONFIRMATION'
            return self._build_summary(session_id)

    def get(self,session_id:str):
        return application_details.get(session_id)

    def handle_edit_request(self, message: str, session_id: str):
        application = application_details.get(session_id)
        if "email" in message:
            new_email = message.split("to", 1)[-1].strip()
            if not validators.is_valid_email(new_email):
                return ("Please provide a valid email.\n\n\n"
                            "Valid email must contain a '@' and end with a domain such as '.com', '.in' etc")
            application['email'] = new_email

        elif "commpany" in message:
            new_company = message.split("to", 1)[-1].strip()
            if not validators.is_valid_company(new_company):
                return f"""Cant apply to the company {new_company}\n\n, you can only apply for the following companies:\n\n['tcs', 'cognizant', 'zoho', 'amazon', 'hcl', 'ibm', 'dxc', 'mahindra', 'tech mahindra', 'techmahindra', 'capgemini',
                           'hexaware', 'oracle', 'virtusa', 'atos', 'dell', 'mphasis', 'freshworks', 'hps', 'kissflow', 'infosys', 'wipro',
                           'lnt', 'l&t', 'ltts', 'lt', 'thoughtworks', 'altimetrik', 'photon', 'intellectdesign', 'ltimidntree', 'walmart',
                           'trimble', '3iinfotech', '3i-infotech', 'ideas2it', 'incedoinc', 'chargebee', 'xoriant', 'logitech', 'aziro', 'borngroup'
                           'hindujatech', 'inspirisys', 'birlasoft', 'spiderindia', 'way2smile', 'teamtweaks', 'pyramidionsolutions', 'happyfox',
                           'fourkites', 'contus', 'ramco', 'softsuave']"""
            application["company"] = new_company
            

        elif "job role" in message:
            new_job_role = message.split("to", 1)[-1].strip()
            if not self.is_valid_value(new_job_role):
                return f"""{new_job_role} is not a valid job role, please enter a valid job role like 'Software Engineer' etc"""
            application["job_role"] = new_job_role

        elif "experience" in message:
            new_experience = message.split("to", 1)[-1].strip()
            if not self.is_valid_value(new_experience):
                return f"{new_experience} is not a valid experience, say something like 'fresher' or '2 years'"
            application["experience"] = new_experience

        else:
            return ("You can say things like 'Edit email to abc@xyz.com'.\n\n\n\n"
                    "Edit company to softsuave\n\n\n\n"
                    "Edit job role to Junior Python Developer\n\n\n\n"
                    "Edit experience to fresher")

        application_details[session_id] = application

        return (
            f"Updated your application:\n"
            f"- email: {application['email']}\n"
            f"- company: {application['company']}\n"
            f"- job role: {application['job_role']}\n"
            f"- experience: {application['experience']}\n"
            "Shall I confirm this application now? Reply with 'yes' or make further changes."
        )
    
    def _try_update_field(self, session_id: str, field: str, message: str) -> bool:
        value = message.strip()

        if field == 'name' and not validators.is_valid_car_model(value):
            return False
        if field == "email" and not validators.is_valid_email(value):
            return False
        if field == "company" and not validators.is_valid_company(value):
            return False
        if field == 'job_role' and not self.is_valid_value(value):
            return False
        if field == 'experience' and not self.is_valid_value(value):
            return False

        application_details[session_id][field] = value
        return True
    
    def get_missing_field(self, application: dict):
        for field in self.required_fields:
            if not application.get(field):
                return field
        return None
    
    def intent_classifier(self, message: str) -> bool:
        prompt = (
            "You are an intent classifier.\n"
            "if this user is asking to view their application's details then reply only 'VIEW' strictly"
            "else if user is asking to delete or exit or stop or cancel their application process, then reply only 'EXIT' strictly "
            "else if user is asking to edit their application or edit some detail in their application, then reply only 'EDIT' strictly"
            f"User: '{message}'\n\n"
        )
        response = self.llm_service.invoke(prompt)
        return  response.content
    
    def is_valid_value(self, message: str) -> bool:
        prompt = (
            f"You are a validity checker. Determine if what the user has provided is a valid 'job role for IT services or consulting company' or a valid 'working experience in years'. They may also say things like 'fresher', '1 years', '2 years' or '3.5 years' etc for experience..:\n"
            f"User: '{message}'\n\n"
            f"Answer with only 'TRUE' or 'FALSE'."
        )
        response = self.llm_service.invoke(prompt)
        return  response.content.strip().upper() == "TRUE"
    
    
    def _build_completed_summary(self, application) -> str:
        return (
            f"Here are your job application details:\n"
            f"- Name: {application.name}\n"
            f"- Email: {application.email}\n"
            f"- company: {application.company}\n"
            f"- Job Role: {application.job_role}\n"
            f"- Experience: {application.experience}\n"
        )
    
    def _build_summary(self, session_id : str) -> str:
        application = application_details.get(session_id)
        return (
            f"Please confirm your job application details:\n"
            f"- Name: {application['name']}\n"
            f"- Email: {application['email']}\n"
            f"- company: {application['company']}\n"
            f"- Job Role: {application['job_role']}\n"
            f"- Experience: {application['experience']}\n\n\n"
            "Shall I confirm your job application? Please reply with 'yes' to confirm or 'no' to cancel your application or Edit to change details."
        )
    
    def _build_view_summary(self, application : dict) -> str:
        return (
            f"These are your application details:\n"
            f"- Name: {application['name']}\n"
            f"- Email: {application['email']}\n"
            f"- company: {application['company']}\n"
            f"- Job Role: {application['job_role']}\n"
            f"- Experience: {application['experience']}"
        )

    async def _handle_confirmation(self, session_id: str, message: str) -> str:

        result = await self.db.execute(select(Application).where(Application.session_id == session_id))
        applied = result.scalar_one_or_none()
        if applied:
            return "You’ve already completed a job application. You may not submit another one"

        msg = message.strip().lower()
        if msg in ["yes", "confirm"]:
            application = application_details.get(session_id)
            print(application)
            application_details[session_id]["state"] == "BOOKING_COMPLETED"
            print("[Application confirmed]", application)

            result = await self.db.execute(select(Application).where(Application.email == application['email']))
            existing = result.scalar_one_or_none()

            if(existing):
                return (
                    "Sorry, application for a job with this email id already exists.\n"
                    "Would you like to change the email?\n\n\n"
                    "You can reply like:\n"
                    "- 'Edit email to abc@xyz.com'"
                )
            
            await self.save_confirmed_application(session_id, application)
            self.is_completed = True

            plain_text = self.plain_txt(application)

            self.send_email(receiver_email= application['email'], subject="Application Confirmed", message=plain_text)

            application_details.pop(session_id, None)
            return "Your job application has been confirmed! We’ll contact you soon with more details."
        elif msg in ["no", "cancel"]:
            application_details.clear(session_id)
            return "Your job application has been canceled. Let me know if you'd like to start over."
        else:
            return "Please reply with 'yes' to confirm or 'no' to cancel your job application or edit to change."
        
    async def save_confirmed_application(self, session_id: str, application: dict):
        new_application = Application(
            session_id=session_id,
            name=application["name"],
            email=application["email"],
            company=application["company"],
            job_role=application["job_role"],
            experience=application["experience"]
        )
        self.db.add(new_application)
        await self.db.commit()

    def plain_txt(self, application):
        return f"""
        Hi {application['name']},
        
        Thanks for applying with us!

        email: {application['email']}
        company: {application['company']}
        Job Role: {application['job_role']}
        experience: {application['experience']}

        We’ll contact you soon.
        """
    def send_email(self, receiver_email: str, subject: str, message: str):
        email_msg = EmailMessage()
        email_msg.set_content(message)
        email_msg["Subject"] = subject
        email_msg["From"] = 'anush.softsuave@gmail.com'
        email_msg["To"] = receiver_email

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login("anush.softsuave@gmail.com", "mzss rirg ugqu dwgk")
            server.send_message(email_msg)



        

        
