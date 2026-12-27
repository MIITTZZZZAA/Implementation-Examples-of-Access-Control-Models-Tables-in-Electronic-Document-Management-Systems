<img width="940" height="635" alt="image" src="https://github.com/user-attachments/assets/d5cd2e4b-fd09-4be4-884d-1b3994a3c2e6" />
<img width="734" height="369" alt="image" src="https://github.com/user-attachments/assets/704775de-4232-4cd2-8c7c-12e01b86fec2" />
<img width="502" height="561" alt="image" src="https://github.com/user-attachments/assets/cb04e106-7243-4411-a5a8-80100d2b9980" />



<img width="3744" height="5616" alt="IMG_6768" src="https://github.com/user-attachments/assets/9f69832c-8f73-475a-bc12-b4e211f11e41" /># Implementation Approach for Access Control Models in an Electronic Document Management System

This repository contains the back-end and front-end implementations of an educational system for exploring and visualizing various **information access control models** within the context of an **electronic document management system (EDMS)**.

## 📌 Overview

The back-end is implemented using **Flask** and **SQLAlchemy**, and it dynamically generates entity-relationship diagrams for selected access control models. It is intended as a learning tool to better understand and compare models such as:

- DAC (Discretionary Access Control)
- RBAC (Role-Based Access Control)
- ABAC (Attribute-Based Access Control)
- PBAC (Policy-Based Access Control)
- STaRAC (Spatio-Temporal Role-Based Access Control)
- HBAC (History-Based Access Control)
- RuBAC (Rule-Based Access Control)

The diagrams are generated based on user selections made through a simple Angular frontend, and returned as visual `.png` images.

---

## 🛠️ Technologies Used

- Python
- Flask
- SQLAlchemy
- Graphviz (via `graphviz` Python package)
- lxml, svglib, reportlab (for SVG -> PNG conversion)
- Flask-CORS
- SQLite (optional, via SQLAlchemy)
- Angular (frontend)

---

## 📂 Project Structure

```
.
├── main.py       # Watchdog script to keep the Flask app running
├── script.py     # Flask API + diagram generation logic
```

### 🔁 `main.py`

A watchdog loop that continuously ensures `script.py` stays running. If it exits for any reason, it is restarted.

### 🔧 `script.py`

This is the core of the application. It contains:

- Flask server and `/er-diagram` API endpoint
- Dynamic SQLAlchemy model generation for all supported access control models
- Diagram generation using Graphviz
- SVG post-processing and export to PNG
- Optional restart logic for dynamic reconfiguration

---

## 🚀 How to Run

### Prerequisites

Make sure `Graphviz` and the other dependencies are installed on your system (including the `dot` executable).

### Start the application

```bash
python main.py
```

This starts the watchdog, which runs the actual Flask server in `script.py`.

---

## 📤 API Usage

### Endpoint: `/er-diagram`

**Method:** `POST`  
**Description:** Generates a new ER diagram based on selected models and options.

#### Payload structure:

```json
{
  "options": ["RBAC", "ABAC", "DAC", ...],
  "STaRAC": ["location", "time"],
  "DAC_Files": ["document", "repo"],
  "DAC_Types": ["ownership", "access"],
  "RBAC": ["access", "operations"],
  "HBAC": ["activity", "flag"],
  "ABAC": ["user", "document"],
  "PBAC": ["department", "company"],
  "RuBAC": ["permissions", "others"]
}
```

#### Response:

- Returns a `PNG` file representing the ER diagram.

---

## 🧠 How It Works

1. Based on the incoming JSON payload, the backend dynamically constructs a data model using SQLAlchemy's `type()` and metadata reflection.
2. These models are converted into an **Entity-Relationship diagram** using Graphviz.
3. The diagram is enhanced with interactivity and style (SVG), then converted to PNG.
4. The resulting image is returned as a downloadable file.

---

## 📌 Use Case

This system can be used for:

- **Educational purposes** – teaching students how access control models work.
- **Research and documentation** – exploring combinations of models and how entities interact.
- **Prototyping or testing** – understanding schema implications of model combinations in real-time.

---

## 📎 Notes

- Frontend (Angular + Angular Material) is kept minimal and only responsible for sending options and displaying the diagram.
- Backend is stateless; each request rebuilds the schema from scratch.

## 🖼️ Front-End (Angular)

The front-end is built using **Angular** and **Angular Material**. It provides an interactive UI for selecting access control models and visualizing their structure.

### 🔹 Features:

- UI components for selecting access control models (DAC, RBAC, ABAC, etc.)
- Tasble components displaying details and attributes specific to each model
- Diagram visualization after sending selections to the back-end
- Modular architecture with components such as `<app-table>`

### 🔹 Technologies:

- Angular 16
- Angular Material
- TypeScript
- RxJS
- Angular HTTP Client

### 🔹 API Communication

The front-end communicates with the Flask back-end via a `POST` request to:

```
POST http://localhost:5000/er-diagram
```

**Sample payload:**

```json
{
  "options": ["RBAC", "DAC"],
  "DAC_Files": ["document"],
  "DAC_Types": ["access"],
  "RBAC": ["access"]
}
```

The response is a `.png` image of the dynamically generated ER diagram, which is rendered directly in the UI.

### 🔹 Run Front-End

```bash
cd frontend
npm install
ng serve
```

Then open [http://localhost:4200](http://localhost:4200) in your browser.
