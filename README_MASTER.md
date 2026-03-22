# Agentic AI Platform - Developer Assessment

## Overview

Welcome to the developer assessment program. This assignment evaluate your ability to build production-grade, autonomous agentic AI systems for private equity finance operations using the Agno Framework and Claude/OpenAI/Gemini.

**What we're looking for**: Developers who can architect sophisticated multi-agent systems, write clean production code, build polished UIs, and understand finance domain enough to make agents genuinely useful.

---

## Assignment

### Multi-Company Month-End Close Orchestration
**Focus**: Month-end close automation across 8 portfolio companies  
**Complexity**: High orchestration complexity, complex accounting rules  
**Best for**: Developers with accounting/ERP background  
**Time estimate**: 40-50 hours  

**Key challenges**:
- Complex multi-company consolidation with intercompany eliminations
- Revenue recognition (ASC 606) compliance
- Variance analysis with AI-generated commentary
- Trial balance validation and accrual management

---

## Universal Technical Requirements

All assignments share these core requirements:

### Required Technology Stack

#### Core Framework
- **Agno Framework** (latest stable version) - Multi-agent orchestration
- **LLM** - Claude/Gemini/OpenAI
- **Python** - Latest stable version

#### Frontend
- **React** with TypeScript (required)
- **Next.js** or **Vite** 
- **Tailwind CSS** for styling
- **shadcn/ui** component library
- Modern charting library (Recharts, Visx, Tremor, or Nivo)
- WebSocket client (Socket.io) for real-time updates

#### Backend
- **Node.js with NestJS/Express** OR **Python with FastAPI**
- **PostgreSQL** (primary database)
- **Redis** (agent coordination, caching, pub/sub)
- **Task queue** (BullMQ for Node.js, Celery for Python)
- **ORM** (Prisma for Node.js, SQLAlchemy for Python)

#### Email & Notifications
- **SendGrid** or **Resend** for production email delivery
- **React Email** (Node.js) or **Jinja2** (Python) for templates

#### Infrastructure
- **Docker & Docker Compose** (required)
- Setup time: < 15 minutes from clone to running app

### Agent Requirements

**Minimum 8 agents, ideally 10+**:
- 1 Orchestrator/Master Agent (required)
- 7-9+ Specialized Agents
- All agents must use Agno Framework for coordination
- All agents must use Claude API for reasoning

**Agent capabilities**:
- Autonomous operation (scheduled triggers, event-driven workflows, ad-hoc triggers)
- Inter-agent communication (shared memory, handoffs)
- Decision making within defined guardrails
- Human escalation for edge cases

### Autonomous Operation Requirements

**Critical**: System must work WITHOUT manual triggering.

✅ **Required autonomous behaviors**:
- Scheduled jobs (daily, weekly, monthly)
- Event-driven workflows (data arrives → agents activate)
- Proactive email alerts (agents detect issues → send emails)
- Continuous monitoring (real-time data updates)
- Self-healing (retry logic, error recovery)

❌ **Not acceptable**:
- "Run Analysis" button users must click
- Manual triggering of agent workflows
- Static dashboards without live updates
- Email templates that require manual sending

### Email & Notification Requirements

**Automated email delivery**:
- Daily/weekly summary emails (scheduled)
- Real-time alerts (triggered by conditions)
- Stakeholder-specific content (personalized)
- Production-ready templates (professional, branded)

**Email types to implement**:
- Executive summaries (to PE partners, CFOs)
- Issue alerts (critical findings requiring attention)
- Status updates (progress reports)
- Insights & recommendations (AI-generated)

### UI/UX Requirements

**Must include**:
- Professional, polished interface (production-quality design)
- Real-time updates (WebSocket integration showing agent activity)
- Complex data visualizations (charts, tables, heatmaps)
- Responsive design (works on desktop, tablet)
- Loading states and error handling
- Intuitive navigation

**Dashboard components**:
- Portfolio overview (aggregate metrics)
- Company/entity drill-downs
- Agent activity feed (real-time)
- Alert/notification center
- Reports & exports section

### Data Quality Standards

**Your solution must**:
- Load provided sample data correctly
- Handle data validation and errors gracefully
- Maintain data integrity (financial math must be correct)
- Support time-series analysis (historical trends)
- Enable export (CSV, Excel, PDF)

### Code Quality Standards

**Required**:
- TypeScript strict mode OR Python type hints
- Meaningful variable/function names
- Error handling throughout
- Environment variable configuration
- Comments for complex logic

**Bonus**:
- Unit tests for critical functions
- Integration tests for agent workflows
- API documentation (Swagger/OpenAPI)
- Performance optimization

---

## Sample Datasets

Realistic, production-quality datasets provided for each assignment:

- **Assignment**: 8 portfolio companies, 3 months detailed trial balances, budgets, intercompany transactions

**Dataset characteristics**:
- Realistic industry-specific metrics
- Intentional issues for agents to find (miscategorizations, missing accruals, variances)
- Sufficient volume for meaningful analysis
- Proper financial relationships (debits=credits, assets=liabilities+equity)

📋 [Full Dataset Specifications](./dataset_specifications.md)

---

## Deliverables Checklist

### 1. Fully Functional Platform ✅
- [ ] All required agents operational
- [ ] Frontend deployed and accessible
- [ ] Backend API functional
- [ ] Database seeded with sample data
- [ ] Autonomous workflows executing correctly
- [ ] Emails being sent (can use test mode)

### 2. Source Code 💻
- [ ] Complete GitHub repository (private with access)
- [ ] Clean commit history (meaningful messages)
- [ ] `.gitignore` properly configured
- [ ] No sensitive credentials committed

### 3. Documentation 📚
- [ ] `README.md` with setup instructions
- [ ] Architecture diagram (system design)
- [ ] Agent workflow diagrams
- [ ] Database schema documentation
- [ ] API documentation (if applicable)
- [ ] Known limitations / future improvements

### 4. Docker Setup 🐳
- [ ] `Dockerfile(s)` for all services
- [ ] `docker-compose.yml` for full stack
- [ ] `.env.example` with all required variables
- [ ] Setup completes in < 15 minutes

### 5. Video Demo 🎥
- [ ] 5-8 minute walkthrough video
- [ ] Show autonomous operation (no clicking "run" buttons)
- [ ] Demonstrate real-time agent activity
- [ ] Show email generation
- [ ] Walk through key features
- [ ] Upload to YouTube/Loom (unlisted link acceptable)

### 6. Written Summary 📝
- [ ] Brief description of approach (500-1000 words)
- [ ] Key architectural decisions and rationale
- [ ] Challenges faced and solutions
- [ ] What you'd improve with more time

---

## Evaluation Criteria

### Agent Implementation (35-40 points)
- **Agent intelligence**: Do agents make sound decisions?
- **Agno Framework usage**: Proper implementation of framework patterns?
- **LLM API utilization**: Well-engineered prompts? Effective use of reasoning?
- **Inter-agent collaboration**: Do agents coordinate effectively?
- **Error handling**: Graceful degradation? Retry logic?

### Autonomous Operation (20-25 points)
- **Scheduling**: Jobs execute on schedule?
- **Event-driven workflows**: Triggered correctly by events?
- **Proactive behavior**: Agents detect issues and act autonomously?
- **Email delivery**: Automated emails sent correctly?
- **Continuous monitoring**: System runs without manual intervention?

### Code Quality (10-15 points)
- **Readability**: Clean, understandable code?
- **Type safety**: TypeScript strict / Python type hints?
- **Error handling**: Comprehensive error management?
- **Architecture**: Well-organized, maintainable structure?
- **Best practices**: Following framework/language conventions?

### UI/UX (10-15 points)
- **Design quality**: Professional, polished interface?
- **Usability**: Intuitive navigation and interactions?
- **Real-time updates**: Live data refreshes smoothly?
- **Data visualization**: Effective charts and tables?
- **Responsiveness**: Works across screen sizes?

### Domain Understanding (10-15 points)
- **Financial accuracy**: Calculations correct?
- **Business logic**: Appropriate handling of finance concepts?
- **Realistic insights**: AI-generated content makes sense?
- **Stakeholder value**: Would this genuinely help a CFO/PE partner?

### Documentation (5 points)
- **Setup clarity**: Can someone else run it easily?
- **Architecture explanation**: System design well-documented?
- **Code comments**: Complex logic explained?

### How to Submit

**1. Code Repository**
- Private repo with access granted to: [hello@talentdeel.com]

**2. Video Demo**
- Upload to YouTube (unlisted) or Loom
- Include link in repository README

**3. Email Submission**
Send to: **hello@talentdeel.com**

Subject: `[Dev Assignment Submission] [Your Name] - Assignment [1]`

Include:
- Link to repository
- Link to video demo
- Any special setup notes
- Contact information for follow-up

**4. Optional: Live Demo**
If passing initial review, we may schedule a 30-min live demo where you:
- Walk through your code
- Explain architectural decisions
- Demonstrate the platform live
- Answer technical questions

---

## Evaluation Timeline

- **Initial review**: 2-3 business days
- **Feedback**: Pass/fail decision with brief feedback
- **Passing candidates**: Invited to final round (technical deep-dive + culture fit)

---

## Frequently Asked Questions

**Q: Can I use a different tech stack?**  
A: Agno Framework + Any LLM API + React are required. Backend language (Node.js or Python) is your choice. Other dependencies (databases, queues) must align with requirements.

**Q: How much time should I spend on UI vs agents?**  
A: Aim for 60% agents/backend, 40% frontend. Both matter, but agent intelligence is primary evaluation focus.

**Q: Do I need to handle authentication?**  
A: No. Assume single-user local deployment. Focus on core functionality.

**Q: Can I use AI coding assistants (Cursor, Copilot)?**  
A: Yes, absolutely. We use them too. We're evaluating your system design and problem-solving, not whether you can type boilerplate.

**Q: What if I get stuck?**  
A: Email questions to hello@talentdeel.com. We respond within 24 hours. Don't suffer in silence.

**Q: Is the dataset real?**  
A: No, it's synthetic but realistic. Generated to mirror actual PE portfolio company data.

**Q: Can I modify the dataset?**  
A: You can transform/clean it, but must demonstrate loading the original first. Document any changes.

**Q: How much should I document?**  
A: README should be clear enough for another developer to run your app in 15 minutes. More is fine, but don't over-invest.

**Q: Should I deploy to cloud?**  
A: Not required. Docker Compose local deployment is sufficient. Cloud deployment is bonus, not expected.

**Q: What about bonus challenges?**  
A: Optional. Only attempt if you've nailed core requirements. Better to have excellent core than mediocre core + partial bonuses.

**Q: Can I see example submissions?**  
A: No, to maintain fairness. But your video demo should show what "good" looks like.

---

## Contact & Support

**Email**: hello@talentdeel.com  
**Response time**: Within 24 hours on business days

**Questions encouraged about**:
- Technical clarifications
- Dataset issues
- Setup problems
- Timeline adjustments

**We won't answer**:
- "How would you implement X?" (that's what we're evaluating)
- "Is this approach good enough?" (trust your judgment)
- "Can you review my code before submission?" (no pre-reviews)

---

## What Happens After Submission?

### Passing Candidates
1. **Technical deep-dive** (60 min): Walk through your code, architecture decisions, trade-offs
2. **Pair programming session** (45 min): Extend your system with new feature
3. **Team culture fit** (30 min): Meet the team, discuss ways of working
4. **Offer**: Competitive salary, benefits

### Timeline
- Day 1: You submit assignment
- Day 2: Our initial review
- Day 3-4: Final round interviews
- Day 4-5: Offer (if successful)

---

## Why This Assessment?

**Standard coding interviews test:**
- Algorithm knowledge
- Data structures
- Leetcode-style problems

**Our assessment tests:**
- Real-world system design
- Autonomous AI agent orchestration
- Production code quality
- Domain understanding (finance)
- End-to-end delivery (frontend + backend + AI)

**We believe** this better predicts success in the actual role: building autonomous AI systems for complex finance operations at PE firms.

---

## Final Notes

**Remember**: We're not looking for perfection. We're looking for:
- Clear thinking and good judgment
- Production-quality engineering
- Genuine understanding of the problem domain
- Ability to ship complete, working systems

**Your assignment should demonstrate**: "This person can build the TalentDeelplatform we envision."

Good luck! We're excited to see what you build. 🚀