import os
# MANDATORY: These must be at the very top to override framework defaults
os.environ['OTEL_SDK_DISABLED'] = 'true'
os.environ['OPENAI_API_KEY'] = 'sk-111111111111111111111111111111111111111111111111'

import streamlit as st
import json
import pandas as pd
from crewai import Agent, Task, Crew, Process, LLM

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Streamlit Page Config
st.set_page_config(page_title="SentinLLM: Agentic Log Analysis", page_icon="🛡️", layout="wide")

# Title and Description
st.title("🛡️ SentinLLM: Agentic Log Analysis & Threat Mitigation")
st.markdown("""
This is a **Multi-Agent Cyber Defense System** built for the TCS GenAI Internship POC. 
It uses autonomous agents to analyze server logs and recommend mitigation strategies.
""")

# Sidebar for controls
with st.sidebar:
    st.header("Configuration")
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        st.error("⚠️ GROQ_API_KEY not found in .env")
    else:
        st.success("Groq API Key detected!")
    
    st.divider()
    st.subheader("Agent Status")
    st.text("SOC Analyst: ONLINE")
    st.text("Security Engineer: ONLINE")

# Function to run the analysis
def run_sentinllm(log_data):

    if not api_key:
        st.error("Missing Groq API Key!")
        return

    with st.spinner('Agents are coordinating defense...'):
        # 1. Initialize LLM using CrewAI's native class (This bypasses OpenAI defaults)
        llm = LLM(
            model="groq/llama-3.3-70b-versatile",
            api_key=api_key,
            temperature=0
        )

        # 2. Define Agents
        analyst = Agent(
            role='Senior SOC Analyst',
            goal='Identify cyber attack patterns in logs.',
            backstory="Expert in network forensics. You find threats like Brute Force and SQL Injection.",
            verbose=True,
            allow_delegation=False,
            llm=llm
        )

        engineer = Agent(
            role='Security Engineer',
            goal='Provide mitigation strategies.',
            backstory="Expert in Linux hardening and OWASP. You provide CLI commands to stop attacks.",
            verbose=True,
            allow_delegation=False,
            llm=llm
        )

        # 3. Define Tasks
        task_analysis = Task(
            description=f"""Analyze the following server logs:\n\n{log_data}\n\n
            1. Identify all unique suspicious IP addresses.
            2. Classify the type of attack (e.g., Brute Force, SQL Injection).
            3. Return a JSON object at the end of your report with the count of each attack type, format: {{"Brute Force": 5, "SQL Injection": 2}}.
            """,
            agent=analyst,
            expected_output="A detailed report and a JSON summary of threat counts."
        )


        task_mitigation = Task(
            description="Based on the findings, provide specific commands to block the IPs and fix the code.",
            agent=engineer,
            expected_output="Actionable mitigation steps including firewall rules."
        )

        # 4. Create Crew
        crew = Crew(
            agents=[analyst, engineer],
            tasks=[task_analysis, task_mitigation],
            verbose=True,
            process=Process.sequential,
            manager_llm=llm, # Force the manager to use Groq
            memory=False      # Disable memory to prevent OpenAI embedding calls
        )

        return crew.kickoff()

# Main Execution Interface
uploaded_file = st.file_uploader("Upload Server Logs (txt/log)", type=["txt", "log"])

if uploaded_file and st.button("🚀 Run SentinLLM Analysis", type="primary"):
    log_content = uploaded_file.read().decode("utf-8")
    result = run_sentinllm(log_content)

    if result:
        st.success("Analysis Complete!")
        st.subheader("🕵️ Agent Findings & Mitigation Plan")
        st.markdown(result)
        
        # Visualization
        try:
             # Extract JSON from the result (simple heuristic)
             json_str = result.raw.split('```json')[1].split('```')[0] if '```json' in result.raw else result.raw[result.raw.find('{'):result.raw.rfind('}')+1]
             data = json.loads(json_str)
             df = pd.DataFrame(list(data.items()), columns=['Threat Type', 'Count'])
             st.subheader("📊 Threat Distribution")
             st.bar_chart(df.set_index('Threat Type'))
        except Exception as e:
             st.warning(f"Could not generate chart: {e}")
