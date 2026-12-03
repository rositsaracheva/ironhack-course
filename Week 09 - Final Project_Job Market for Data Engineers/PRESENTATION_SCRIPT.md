# Presentation Word-for-Word Script — SwipeHire (12 Slides · ~13 Min)

Dynamic, process-focused, engaging, and written for literal word-for-word reading — no static snapshot counts to memorize! Stage clicks appear in *[italics]*.

---

## Slide 1 — Title (`~0:30`)
Hi everyone! Quick question before I start: how many of us are about to spend the next few weeks scrolling endlessly through job boards?

That's why, over the past **one week**, I built **SwipeHire** — a live **Job Market Analytics Pipeline** and Tinder-style matching app for Data Engineers. Instead of a static classroom exercise, I wanted to build a real **end-to-end** system we can actually use.

---

## Slide 2 — Problem & Project Overview (`~0:45`)
Because let's be honest — job hunting today is exhausting. One site shows hourly pay in dollars, another shows yearly pay in euros, skills are hidden inside walls of text, and job boards never tell you **why** you're a match — or what skill you should learn next.

So I built one automated pipeline that powers **two live products**. First, a **3-page Databricks BI Dashboard** to track what the market actually wants. And second, **SwipeHire** — where candidates swipe through matching jobs, recruiters discover the best talent, and a personal **Skill Gap Coach** shows you what to study next.

---

## Slide 3 — End-to-End Architecture (`~1:05`)
So how does a messy job posting on the internet turn into a smart match on your phone? It moves through **three clear stages**.

On the left, we have **local ingestion**. I run **Apache NiFi** in Docker on my Mac to pull fresh job postings from **four public APIs** and upload those raw JSON files into Databricks.

In the middle, inside **Databricks Unity Catalog**, is my **Medallion Lakehouse pipeline**. **Bronze** stores the raw feed untouched. **Silver** cleans everything and removes duplicates across sources. And **Gold** shapes the data into a **Star Schema**, validates quality, and scores every match. Right underneath, a **daily Serverless Job** runs all five steps automatically every morning at 7 AM, so the data stays fresh.

Finally, on the right, Gold powers **two live apps**: my **3-page BI Dashboard** and **SwipeHire**, which works both on Databricks and straight on your phone.

---

## Slide 4 — Part 1: Apache NiFi & Databricks CLI (`~1:00`)
Let's zoom into that first stage. Inside Docker, I built a reusable **four-step flow** in **Apache NiFi**. Every hour, a timer triggers the API call, stamps the file with the current date and time, and saves it locally as JSON.

I built this flow once for **Jobicy**, and then cloned it for **RemoteOK**, **Arbeitnow**, and **Himalayas**. Together, they give us a live mix of **European on-site and hybrid jobs** alongside **global remote roles**. I actually tested a fifth API called Remotive at first — and dropped it right away because it ignored my filters and barely returned anything.

I chose NiFi because Databricks Free Edition blocks direct calls to external APIs, and separating ingestion makes retries and monitoring much cleaner. From there, the **Databricks CLI** with secure **OAuth** login uploads the latest JSON snapshots straight into my Bronze volume.

---

## Slide 5 — Part 2: Bronze & Silver (`~1:00`)
Once the files land in Databricks, **Bronze** saves every raw posting untouched, along with **lineage** metadata like the exact file name and timestamp — our safety net whenever an API changes its format.

Then comes the fun part: cleaning up real-world chaos in **Silver** using **PySpark**. Every time the pipeline runs, Silver strips messy **HTML** out of job descriptions and converts every salary — hourly, monthly, and across different currencies — onto one fair scale: **annual EUR**.

Silver also derives each job's **work mode**, flags the **Data Roles**, and extracts key **tech skills** using **regex**. Finally, because the same job can appear in multiple snapshots or across different boards, Silver deduplicates automatically — and instead of tossing a coin, it always keeps the **richest** version with salary and more details.

---

## Slide 6 — Part 3: Gold Star Schema & Data Quality Gate (`~1:05`)
In the **Gold** layer, I model the clean data into a **Kimball Star Schema** using SQL, so our dashboard and app stay fast. In the center sits one main fact table of unique job postings, surrounded by four simple dimensions — **Company**, **Location**, **Date**, and **Skill**. Because one job usually asks for several skills, I added a small **bridge table** connecting jobs and skills so our salary numbers never get double-counted.

Think of my **Data Quality Gate** like the bouncer at the door of a club. On every run, before any data is allowed into SwipeHire, it has to pass **12 automated checks** — no empty feeds, **no duplicates**, no missing titles, realistic salaries, matching table links, and working apply links. If even one check fails, the bouncer locks the door, logs the exact error, and **stops the pipeline** before broken data ever reaches our users.

---

## Slide 7 — Part 4: 3-Page Databricks BI Dashboard (`~0:55`)
On top of Gold, I published a **3-page Databricks BI Dashboard** on the **Serverless SQL Warehouse**, with four global filters at the top so anyone can slice the live market.

On **Page 1, Market Overview**, you see the main KPIs, the split between remote, hybrid, and on-site roles, **EUR salaries**, and the top hiring companies.

*[Click button 2 — Skills Radar]* Page 2 is my favorite — **Skills Radar** basically tells us what our next study weekend should look like! Right now, **Python and SQL** lead the market alongside **GenAI and dbt**, and you can also see which skill pairs employers ask for together most often.

*[Click button 3 — Pipeline Health]* And on **Page 3, Pipeline Health**, we see our live **12 out of 12 PASS** quality scorecard plus the row counts flowing from Bronze to Silver to Gold on the latest run.

---

## Slide 8 — Part 5: 100-Point Match Engine (`~0:45`)
We've all wondered how mysterious recruiting algorithms decide our fate. In SwipeHire, there is **no black box** — every single point out of 100 is transparent. **60%** comes from skill overlap, **20%** from work mode, **10%** from seniority, and **10%** from salary fit.

To protect privacy and avoid touching real personal data, I created my own Junior Data Engineer profile alongside **30 synthetic personas**. Every time the pipeline refreshes, the engine re-scores every candidate against the latest open jobs and ranks them into **Strong**, **Good**, and **Potential** match tiers.

---

## Slide 9 — Part 6: SwipeHire App (`~0:30`)
Then I turned Gold into **SwipeHire**, a mobile-friendly Streamlit app with four tabs: **Swipe Jobs** for candidates, **Recruiter** for hiring teams, **Matches and Coach** for mutual matches and skill gaps, and **Market Analytics** for our key charts.

And the best part? You don't even need a Databricks account to try it. In just two minutes, I'm going to drop a public link in the Zoom chat so you can test it live on your own phone!

---

## Slide 10 — Part 7: Daily Serverless Job DAG (`~0:45`)
Now, nobody wants to wake up at **7 AM** every morning just to click 'Run' on five notebooks. So I put the entire Lakehouse pipeline on autopilot using one daily **Serverless Databricks Lakeflow Job**.

Because all five steps live inside Databricks, Lakeflow Jobs handles the task order, retries, and my **Data Quality Gate** natively — so there's no separate Airflow server to maintain. And as you can see in the screenshot, the scheduled **7 AM run** already executed on its own and turned completely green while I was still having coffee.

---

## Slide 11 — Limitations & Future Improvements (`~1:00`)
Of course, building all of this in **one week** comes with a few limitations that I would love to improve next.

First, right now NiFi downloads fresh files every hour on my Mac, while I still run the upload script manually. Next, I would automate that upload and safely **delete each local JSON file** once it arrives in Databricks, so it never fills up my hard drive.

Second, as job volumes grow, I would switch Bronze to **Databricks Auto Loader** for incremental loads, loop through full API **pagination**, and keep historical snapshots so we can watch how salaries and top skills evolve over time.

And third, external job APIs can have messy labels — for example, one job board labeled a **Data Engineering Intern** role as **Senior**. So next, I would trust the actual job title first instead of the API's level tag, and also add Slack or email alerts whenever a quality check fails.

---

## Slide 12 — Live Demo & Q&A (`~3:00`)
Now for the best part — let's see it live! I'm dropping the public **SwipeHire** link (`https://swipehire-rosi.streamlit.app`) into the Zoom chat right now. Feel free to open it on your phone and test your own skills along with me.

*[Show NiFi tab briefly, then Databricks Dashboard & Job Runs]* First, a quick peek under the hood: here is my **Apache NiFi** canvas with all four Process Groups, and here in **Databricks** is my live BI Dashboard and our green scheduled runs.

*[Click the green button on Slide 12 to open SwipeHire]* And here is **SwipeHire** opening right in the browser with **zero login**. Every visitor gets their own private session, so we can all swipe at the same time.

It opens on my own profile. On this top **Strong Match** card, you see why it matches, my matching and missing skills, and inside *Score Breakdown*, the exact points plus the direct Apply link.

Notice that little green badge saying *Recruiter liked your profile*. Let's see what happens when I click **Like and Save**... *[click Like / Save]* ...boom — a **Mutual Match** with balloons!

Now imagine one of you wants to test your own profile. I open **Filters**, turn **Enter My Own Skills** on, and add **AWS** — *[add AWS]* — and immediately the app re-scores every live job on the spot.

*[Click Matches & Coach tab]* Over in **Matches and Coach**, you see our Mutual Matches, Saved Jobs, and my **Skill Gap Coach** showing what to learn next — and notice that since I just added **AWS**, it already vanished from my skill gaps live!

*[Click Recruiter, then Market Analytics]* Finally, the **Recruiter** tab flips the app so hiring teams can swipe top candidates, and **Market Analytics** brings live KPIs, top skills, and the **12 out of 12 PASS** scorecard straight to your phone.

Thank you so much for listening — I'd love to hear your questions!
