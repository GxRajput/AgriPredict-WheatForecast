[Image][Image]**AGRIPREDICT**

**Crop Price Forecasting and Farm ERP**

**Final Year Project Proposal**

**Project Modules
**Frontend, Backend, Database, ML Model

**Department of Information Technology / Computer Science
**Faculty of Computing and Engineering
University of Layyah

Date of Submission: 19-10-2026

Contents

[Abstract 3](#_Toc244513428)

[1. Introduction 3](#_Toc244513429)

[2. Problem Statement 6](#_Toc244513430)

[3. Objectives 7](#_Toc244513431)

[4. Requirements (Functional and Non Functional) 8](#_Toc244513432)

[4.1 Functional Requirements 8](#_Toc244513433)

[4.2 Non Functional Requirements 9](#_Toc244513434)

[5. Related Work 10](#_Toc244513435)

[6. Proposed Methodolgy & System 11](#_Toc244513436)

[6.1 System Overview and Architecture 11](#_Toc244513437)

[6.2 Proposed data flow 12](#_Toc244513438)

[6.3 Tools and Technologies 12](#_Toc244513439)

[6.4 Development Approach 13](#_Toc244513440)

[6.5 Machine Learning Plan 14](#_Toc244513441)

[6.6 System Architecture and Methodolgy 15](#_Toc244513442)

[7. Timeline and Gantt Chart 16](#_Toc244513443)

[8. References 17](#_Toc244513444)

# Abstract

AgriPredict is an Android application designed to help farmers make better decisions about crop prices, weather conditions, and farm expenses. Farmers often face difficulties in finding reliable market information, predicting crop prices, and managing their financial records. The application will be developed using React Native with JavaScript and JSX. React Native will be used to build the Android application and its user interface. It will use machine learning to predict crop prices for the next seven and thirty days. The main model, Amazon Chronos-T5-Small, will be fine-tuned using available historical crop price data and compared with XGBoost and a simple seasonal prediction method to identify the most accurate approach. The app will also provide weather updates, market rates, and information about nearby potential buyers. Farmers can record crop production, expenses, sales, and labour payments to calculate profit or loss for each crop. It will support English and Urdu languages and allow users to export financial reports in PDF and Excel formats. The system will be evaluated for prediction accuracy, financial calculations, usability, and reliability. Overall, AgriPredict aims to help farmers manage their finances and make more informed farming and selling decisions.

1. Introduction

Agriculture is one of the most important sectors in Pakistan because it provides food, employment, and income to a large part of the population. Many families depend on farming for their daily needs, while several other people earn their living through activities connected to agriculture. These activities include the supply of seeds and fertilizers, transportation of crops, storage, and selling agricultural products in markets. Agriculture also provides important raw materials for different industries. Therefore, the success of farming is important not only for individual farmers but also for the country's economy. Despite its importance, farmers face many challenges when planning their farming activities, managing their financial records, understanding market conditions, and deciding when to sell their crops. These difficulties can affect their income and make it harder for them to manage their farms efficiently. Finding suitable buyers is another concern for farmers. After harvesting their crops, farmers need to connect with people or businesses that may be interested in purchasing their products. Potential buyers may include grain merchants, mills, wholesalers, and agricultural traders. However, identifying buyers in nearby areas can take time, particularly when farmers do not have an easy way to search for relevant market contacts. A location-based buyer discovery feature can make this process more convenient by helping users find potential buyers according to a selected location. AgriPredict will include this feature to support the search for nearby businesses that may be relevant to crop selling. The information displayed by the application will help users identify potential contacts, but it will not guarantee that a listed business is currently purchasing a particular crop or offering a suitable price.

One of the major challenges faced by farmers is the continuous change in crop prices. The market prices of crops such as wheat, rice, cotton, and maize may rise or fall over time. These changes can depend on several factors, including the amount of crop available in the market, buyers' demand, weather conditions, and other market-related circumstances. When farmers do not have access to useful price information, they may find it difficult to decide whether they should sell their crops immediately or wait for a possible change in price. Selling at a low price may reduce their earnings, while waiting without reliable information may also create uncertainty. For this reason, access to historical market prices and estimated future prices can provide useful support when farmers are planning their sales. Although price forecasts cannot guarantee what the market price will be, they can help farmers understand possible price changes and consider different selling options before making a decision. Historical crop price information is useful because it allows farmers and the forecasting system to examine how prices have changed over time. By studying past values, a forecasting model may identify patterns that can help estimate future prices. However, crop prices do not always follow the same pattern, and unexpected market changes can affect the results. Therefore, a forecasting system needs to be tested carefully rather than assuming that every prediction will be correct. In this project, AgriPredict will include a machine learning component to estimate crop prices for the next seven days and thirty days. Amazon Chronos-T5-Small will be evaluated as the main forecasting model. Its results will be compared with an XGBoost regression model and a simple seasonal prediction method. This comparison will help determine which method performs better on the available historical crop price data. The final results will depend on the quality, quantity, and availability of the data used during development and evaluation.

Another important challenge in farming is the management of expenses and income. Farmers spend money on many activities throughout the crop production process. These expenses may include purchasing seeds, fertilizers, and pesticides, paying for irrigation, using machinery, transporting crops, and hiring workers. If these costs are not recorded properly, farmers may lose track of how much money they have spent. They may remember some expenses but forget others, which can make their financial calculations inaccurate. Without organized records, it can also be difficult to compare the cost of producing different crops or understand which crop has provided better financial results. Keeping proper records of expenses and sales can help farmers understand where their money is being spent and how much income they receive after selling their crops. Calculating profit or loss is another important part of farm management. The money received from selling a crop does not represent the actual profit because the farmer must first consider the costs involved in producing and selling it. For example, a farmer may earn money from selling wheat, but the final financial result depends on the amount spent on seeds, fertilizers, irrigation, labour, transportation, and other related activities. If these expenses are not included in the calculation, the farmer may incorrectly estimate the profit. AgriPredict will provide features for recording farm expenses and sales, managing labour payments, and calculating crop-wise profit or loss. By organizing this information in one place, the application will make it easier for users to review their financial records and understand the financial results of their farming activities. Weather conditions are also important when planning agricultural work. Changes in rainfall, temperature, and other weather conditions can affect farming activities and crop production. Farmers may need weather information when deciding how to organize their daily work. For example, expected rainfall or changes in temperature may influence the timing of certain farm activities. Without accessible weather information, farmers may find it more difficult to plan their work according to changing conditions. AgriPredict will provide weather information as one of its supporting features so that users can check available conditions while managing their farming activities. This information will be presented as a source of planning support. It will not be treated as a guarantee of crop production results or future market prices.The application will be developed using React Native, JavaScript, and JSX. These technologies will be used to build the Android application and its user interface. React Native components will be used to design application screens and provide navigation between different features.The screens will be designed to present information clearly and allow users to move between the available features without unnecessary complexity. Simple navigation is important because users need to understand where to enter their financial information, where to check crop prices, and how to access other application functions. The application will aim to provide a practical way to manage farm-related information through a mobile device. Its usefulness will depend on the correct implementation of its features, the availability of reliable information, and the accuracy of the calculations and forecasts it provides. To address these challenges, this project proposes AgriPredict, an Android application that combines crop price forecasting and farm management features within a single mobile platform. Instead of requiring farmers to use separate methods for checking prices, reviewing weather information, recording expenses, and calculating financial results, the application will bring these functions together. The purpose of this approach is to make important farming information easier to access and manage. Users will be able to check available crop prices, view weather information, record sales and expenses, manage labour payments, calculate crop-wise profit or loss, and discover potential buyers based on a selected location. Bringing these functions together can reduce the need to maintain separate records for different farming activities and help users find relevant information more conveniently.

The overall aim of AgriPredict is to provide farmers with a convenient digital tool for organizing important farming information and supporting their decisions. Crop price estimates can help users consider possible market changes, weather information can support the planning of farm activities, and buyer discovery can help identify businesses that may be relevant to crop sales. At the same time, financial record management can help users understand their farming costs and calculate their profit or loss more clearly. These features address different farming needs while working together within one application. The project does not assume that technology can remove every challenge faced by farmers. Instead, it aims to make selected tasks easier by providing accessible information, organized records, and estimates that users can consider when making decisions.

# **2. Problem Statement**

Agriculture is an important source of income for many people in Pakistan, but farmers face several challenges when managing their crops and making farming decisions. One major problem is the difficulty of accessing reliable information about crop prices, weather conditions, and market opportunities. Crop prices can change according to the location, date, demand, and supply, making it difficult for farmers to decide when to sell their harvest. Without information about previous prices and possible future trends, farmers may miss better selling opportunities. Weather conditions, such as changes in temperature and rainfall, can also affect farming activities and require farmers to plan their work carefully. However, weather information may not always be available or accurate for every location. These challenges make it difficult for farmers to plan their activities and make informed decisions about growing and selling their crops. Another major problem is the management of farm expenses, income, and financial records. Farmers spend money on seeds, fertilizers, pesticides, irrigation, machinery, transportation, and labour. When these expenses and sales are recorded in notebooks or managed manually, it becomes difficult to maintain accurate records and calculate the actual cost of producing each crop. As a result, farmers may struggle to understand their total expenses, income, profit, and loss. Finding suitable buyers, such as grain merchants, mills, and wholesalers, can also take time because information about these businesses may be available through different sources. Managing crop prices, financial records, weather updates, and buyer information separately increases the difficulty of handling daily farming activities. Therefore, farmers need a simple digital solution that helps them organize their farm records, understand their financial position, access available agricultural information, and discover potential buyers without relying on several separate systems.

The main problem addressed by this project is the lack of a single, easy-to-use Android application that combines crop price forecasting, weather information, farm financial management, and potential buyer discovery. To address this problem, AgriPredict will use historical crop price data to estimate prices for the next seven and thirty days. The project will evaluate Amazon Chronos-T5-Small, XGBoost regression, and a seasonal prediction method to identify the most suitable forecasting approach. The application will also allow farmers to record crop production, expenses, labour payments, and sales, calculate crop-wise profit or loss, view available market and weather information, and export financial reports in PDF and Excel formats. However, the accuracy of these features depends on the quality and availability of data and external services. The system must handle missing or outdated information, evaluate forecasting performance using suitable measures such as MAE and RMSE, verify financial calculations, and protect users' personal and farm records. All predictions will be presented as estimates rather than guaranteed future prices. Through these features, AgriPredict aims to help farmers organize their farming information and make better-informed financial and selling decisions.

# 3. Objectives

1.  To develop an Android application using React Native that gives farmers one place to manage crop information, farm finances, weather information, and market data.
2.  To prepare and evaluate a machine learning model that forecasts selected crop prices for the next seven days and next thirty days using available historical price data and suitable supporting features.
3.  To provide weather-based farming guidance, calculate crop-wise costs and profits, and evaluate the application’s prediction accuracy, usability, and handling of unavailable data.
4.  To provide location based market rate views and help users discover nearby potential crop buyers through a suitable business search service.
5.  To provide English and Urdu interfaces and allow users to export financial reports as PDF and Excel files.

# 4. Requirements (Functional and Non Functional)

Requirements are assigned identifiers and priorities in line with the proposal template. Priority 1 requirements are essential for the main project outcome, Priority 2 requirements improve usefulness, and Priority 3 requirements can be reduced if time or data access becomes a constraint.

## 4.1 Functional Requirements

Table 1: Functional Requirements of AgriPredict

| **Requirement ID** | **Group / Title** | **Description** | **Priority** |
| --- | --- | --- | --- |
| FR-01-001 | Account management | The application shall allow users to register, log in, log out, and manage a basic profile. | 1 |
| FR-01-002 | Personal records | The application shall keep each user's crop and financial records separate from other users' records. | 1 |
| FR-02-001 | Crop management | The user shall be able to add crops and record area, season, sowing details, harvest quantity, and sales. | 1 |
| FR-02-002 | Expense tracking | The user shall be able to record crop related costs such as seed, fertilizer, pesticide, irrigation, machinery, transport, and labour. | 1 |
| FR-02-003 | Financial calculations | The system shall calculate total expenses, revenue, average cost, profit, loss, and crop wise summaries from saved records. | 1 |
| FR-03-001 | Price history | The application shall show available historical prices for selected supported crops and markets, including the date and source when available. | 1 |
| FR-03-002 | Price forecasting | The system shall produce seven day and thirty day crop price forecasts when adequate historical data is available. | 1 |
| FR-03-003 | Forecast evaluation | The development team shall evaluate forecasts using a suitable test set and metrics such as MAE or RMSE. | 1 |
| FR-04-001 | Weather information | The application shall show current or forecast weather for a user selected location when a reliable weather service is available. | 1 |
| FR-04-002 | Farmer guidance | The application shall provide simple guidance based on forecasts and weather information, clearly identifying estimates and limitations. | 1 |
| FR-05-001 | Market comparison | The user shall be able to select a location and compare available market rates for supported crops. | 2 |
| FR-05-002 | Buyer discovery | The user shall be able to search for nearby potential crop buyers and view available business details and map directions. | 2 |
| FR-05-003 | Labour attendance | The user shall be able to record permanent or temporary workers, daily attendance, wage rates, and payments. | 2 |
| FR-06-001 | Language selection | The user shall be able to switch between English and Urdu for the main application screens. | 1 |
| FR-06-002 | Report export | The application shall allow users to export financial summaries to PDF and Excel formats. | 2 |
| FR-06-003 | Learning resources | The application may provide links to selected farmer related educational videos and news resources. | 3 |

## 4.2 Non Functional Requirements

Table 2: Non-Functional Requirements of AgriPredict

| **Requirement ID** | **Group / Title** | **Description** | **Priority** |
| --- | --- | --- | --- |
| NR-01-001 | Usability | The interface shall use clear labels, simple navigation, and readable text suitable for non technical users. | 1 |
| NR-01-002 | Language support | Core screens and key guidance shall be available in English and Urdu. | 1 |
| NR-02-001 | Data security | Authentication details and personal farm records shall be handled using appropriate security controls. | 1 |
| NR-02-002 | Privacy | Location access shall be requested only when needed for location based features, and users shall be able to choose a location manually. | 1 |
| NR-03-001 | Performance | Common screens and saved record calculations shall respond promptly under the tested device and network conditions. | 2 |
| NR-03-002 | Reliability | The app shall show a clear message when market, weather, or buyer services are unavailable instead of displaying fabricated data. | 1 |
| NR-04-001 | Forecast transparency | Forecast screens shall show the forecast period, data date, and an appropriate explanation that predictions are estimates. | 1 |
| NR-04-002 | Maintainability | The code shall separate user interface, data access, financial logic, and forecasting related components where practical. | 2 |
| NR-05-001 | Compatibility | The app shall be tested on selected Android versions and screen sizes supported by the development environment. | 2 |
| NR-05-002 | Cost control | External services shall be selected with usage limits and cost implications in mind. | 1 |

# 5. Related Work

Machine learning is widely used in agriculture to predict crop yields and support farming decisions [1]. Previous research shows that historical data, weather conditions, and other important factors can help improve agricultural predictions. Amazon Chronos-T5-Small is a pretrained time-series model that can predict future values based on past data [6, 7]. AgriPredict will test this model using historical crop prices and compare its results with other methods to identify which model provides more accurate predictions. Since crop prices in Pakistan may behave differently from prices in other regions, the model's performance must be tested using available local data.

Location-based services can help users find businesses near a selected area. Google Places API provides a nearby search feature that can help AgriPredict identify potential buyers, such as grain merchants, mills, wholesalers, and agricultural traders [2]. Weather information can also help farmers understand current conditions and plan their farming activities [5]. However, nearby business listings do not guarantee that a buyer is currently purchasing crops, and weather information alone cannot accurately predict future crop prices.

AgriPredict combines crop price forecasting, buyer discovery, and farm record management in one Android application. Farmers will be able to record their income, expenses, labour costs, and other farming activities. The application will also compare forecasting models using suitable evaluation metrics to assess their performance. The system is intended to help farmers make better-informed decisions by providing estimated crop prices and useful farming information. However, the accuracy of its predictions will depend on the quality and availability of historical crop price data.

# 6. Proposed Methodolgy & System

The project will follow an iterative development approach. The team will first confirm supported crops, intended users, and access to historical price and weather data. The forecasting work will then establish a seasonal naive baseline, prepare and evaluate an XGBoost Regressor, and fine tune the pretrained Amazon Chronos-T5-Small model if data quality and computing resources allow. All models will be evaluated on the same chronological test period. The selected forecasting approach will then be integrated with the Android application and tested alongside the farm management modules.

## 6.1 System Overview and Architecture

The Android application will provide the screens used by farmers. React Native components, written using JavaScript, will manage navigation, validation, calculations, and communication with the selected data services. JSX will be used to define the structure and layout of the application's user interface. A database will store user profiles, crop records, expenses, sales, worker attendance, and other application data. The final storage design will depend on whether the project uses a local database, a cloud database, or a small backend service. User records must be protected and synchronized safely if remote storage is selected. The machine learning component will use Amazon Chronos-T5-Small, a pretrained time series forecasting model, as the primary candidate for fine tuning on historical crop prices from the selected Pakistani markets. The team will prepare daily or weekly price series, check missing values and outliers, and create chronological training, validation, and test sets. Fine tuning will adapt the pretrained model to the available crop price patterns. To judge whether fine tuning adds value, its results will be compared with a seasonal naive baseline and an XGBoost regression model trained on lagged prices, rolling averages, seasonal indicators, market information, and weather variables where reliable aligned data is available. The final choice will be based on held out test performance and practical feasibility, not on the assumption that a pretrained model must be best.

The system will request weather and nearby business information from suitable external services. Network requests will be handled without blocking the main interface. API keys, billing, terms of use, and service coverage will be reviewed before implementation. If a service cannot provide the required information within the project constraints, the app will show a clear limitation or use a documented alternative.

## 6.2 Proposed data flow

1.  Farmer selects a crop and location in the Android app.
2.  The application retrieves available historical prices, weather information, and market or business listings from selected data sources.
3.  The forecasting module prepares the required features and generates the supported price forecast.
4.  The farmer records expenses, labour, harvest, and sales in the farm management module.
5.  The system calculates crop wise costs and profitability and generates PDF or Excel reports.

## 6.3 Tools and Technologies

Table 3: Tools and Technologies

| **Tool or Technology** | **Purpose** |
| --- | --- |
| React Native development environment | Main development environment for building and testing the Android application. |
| JavaScript | Application logic, screen behaviour, validation, calculations, and service integration. |
| JSX | Defines the structure and layout of React Native application screens and interface components. |
| SQLite or Room | Possible local storage option for farm records when offline access is required. |
| Cloud database or backend service | Optional, subject to the final design, to support account authentication and synchronization across devices. |
| Python for model experimentation | Recommended for preparing data, training candidate models, and evaluating forecasting performance. It will not be used to build the Android app itself. |
| Selected weather API | Provides location based weather conditions or forecasts, subject to availability and permitted usage. |
| Google Maps Platform Places API | Potential source for nearby business discovery and map based details, subject to billing and policy requirements. |
| PDF and spreadsheet libraries | Generate downloadable or shareable financial reports in PDF and Excel formats. |
| Git | Version control and collaboration during development. |

The user-facing product will be an Android app only. No iOS application is planned. Python will be used for machine learning experiments and model fine-tuning, while React Native with JavaScript and JSX will be used for Android application development. Since Chronos-T5-Small is not intended to run directly inside a standard Android app, the likely deployment design is a lightweight prediction service that returns forecasts to the app. The team will assess hosting cost, hardware needs, response time, privacy, and internet availability before finalizing this design. If hosted inference is not feasible, the project will document and use the most practical evaluated model deployment option.

## 6.4 Development Approach

1.  Requirements and feasibility: confirm farmer workflows, supported crops, target locations, external data access, and minimum Android version.
2.  Literature review and data preparation: review relevant forecasting research, obtain permitted historical data, inspect missing values, and define evaluation metrics.
3.  System and interface design: prepare user journeys, database structure, screen layouts, and the boundary between the app and prediction service.
4.  Forecasting prototype: establish a seasonal naive baseline, train an XGBoost Regressor, fine tune Amazon Chronos-T5-Small where feasible, and compare MAE and RMSE on a chronological test set.
5.  Core Android development: implement authentication, crop records, financial calculations, labour attendance, and language selection.
6.  Integration: connect the price forecasting module, weather service, market data, nearby buyer search, and report exports where feasible.
7.  Testing and refinement: test calculations against hand checked examples, evaluate forecasts on unseen periods, test service failure cases, and gather feedback from a small number of intended users if permission is available.
8.  Documentation and demonstration: prepare the final report, user guide, presentation, and demonstration dataset.

## 6.5 Machine Learning Plan

The machine learning component is the central research contribution of AgriPredict. The project will use Amazon Chronos-T5-Small, a pretrained time series foundation model, as the primary fine tuning candidate. Chronos models are pretrained on large collections of time series and can generate probabilistic forecasts [6, 7]. The team will fine tune the model on historical prices for a manageable set of crops and markets in Pakistan. Candidate crops may include wheat, cotton, rice, and maize, but the final selection will depend on the availability and consistency of price records. Fine tuning will be attempted only if the amount and quality of local data are adequate; otherwise, the pretrained model will be evaluated without fine tuning and the limitation will be documented. The primary model will be Amazon Chronos-T5-Small, loaded from the public model identifier amazon/chronos-t5-small using the Chronos Forecasting library. Fine tuning will adapt its pretrained time series representations to local crop price sequences. As a comparison model, XGBoost Regressor will use engineered features such as lagged prices, recent price changes, rolling averages, month or season, market location, and weather variables when those variables are available for the same dates. A seasonal naive forecast will provide a simple baseline. The data will be divided by time, with the latest period held out for final testing; random splitting will not be used because it can leak future information into training.

The selected model will produce forecasts for the next seven days and thirty days. Evaluation will use Mean Absolute Error (MAE) and Root Mean Squared Error (RMSE), and forecast intervals will be checked where the model provides probabilistic outputs. Results from Chronos fine tuning, XGBoost, and the seasonal naive baseline will be compared on the same held out dates. The app will display the estimated price or range, forecast horizon, latest data date, and a plain language explanation. If a crop or market has insufficient historical data, the app will clearly state that a dependable forecast is unavailable. Weather predictions will be obtained from a suitable weather forecasting service rather than training a separate weather model, because dependable weather prediction requires specialist meteorological data and infrastructure. Where suitable historical weather and crop price records align, weather variables may be tested as additional inputs to the crop price comparison model. The application will translate the available weather forecast and price trends into cautious, easy to understand decision support for farmers. It will not guarantee prices or provide highly specific agronomic instructions without a reliable supporting source.

## 6.6 System Architecture and Methodolgy

[Image]

Figure 1: System Architecture and Methodolgy

# 7. Timeline and Gantt Chart

The following is a proposed 16 week plan. The actual dates should be aligned with the University's semester calendar. Some activities can overlap, but data feasibility must be confirmed before the forecasting module is treated as complete.

Table 4: Timeline and Gantt Chart

| **ID** | **Task / Phase** | **Duration** | **Schedule** | **Responsible** |
| --- | --- | --- | --- | --- |
| 1 | Requirements and proposal refinement | 2 weeks | Weeks 1 to 2 | All members |
| 2 | Literature review and data source feasibility | 3 weeks | Weeks 2 to 4 | All members |
| 3 | System design, database and interface prototype | 3 weeks | Weeks 4 to 6 | Android and database members |
| 4 | Historical data collection and cleaning | 4 weeks | Weeks 4 to 7 | ML and data member |
| 5 | Baseline and candidate model development | 4 weeks | Weeks 7 to 10 | ML and data member |
| 6 | Android core modules and farm finance | 5 weeks | Weeks 7 to 11 | Android development member |
| 7 | Weather, market and buyer search integration | 3 weeks | Weeks 10 to 12 | Integration member and ML member |
| 8 | Reports, Urdu interface and module integration | 3 weeks | Weeks 12 to 14 | All members |
| 9 | System, usability and model testing | 2 weeks | Weeks 14 to 15 | All members |
| 10 | Final report, presentation and defence preparation | 2 weeks | Weeks 15 to 16 | All members |

**Dependencies:** forecasting model evaluation depends on obtaining suitable historical data. Buyer search and weather integration depend on access to the chosen services and their usage conditions. Final testing depends on integration of the main modules. If reliable price data or an external service is unavailable, the team will reduce the supported crop or location scope and document the limitation.

# 8. References

[1] S. M. Shawon, F. B. Ema, A. K. Mahi, F. L. Niha, and H. T. Zubair, “Crop yield prediction using machine learning: An extensive and systematic literature review,” 2025. Indexed by FAO AGRIS. https://agris.fao.org/search/en/records/6798b56ed6a63682f044df43

[2] Google for Developers, “Nearby Search (New), Places API,” Google Maps Platform documentation. https://developers.google.com/maps/documentation/places/web-service/nearby-search

[3] Google for Developers, “About the Places API (New),” Google Maps Platform documentation. https://developers.google.cn/maps/documentation/places/web-service/op-overview?hl=en

[4] Android Developers, “Android Developers Documentation,” Google. https://developer.android.com/

[5] World Meteorological Organization, “Weather and climate information,” WMO website. https://wmo.int/

[6] Amazon Science, “Chronos: Pretrained Models for Time Series Forecasting,” GitHub repository. https://github.com/amazon-science/chronos-forecasting

[7] A. F. Ansari et al., “Chronos: Learning the Language of Time Series,” Transactions on Machine Learning Research, 2024. https://openreview.net/forum?id=gerNCVqqtR