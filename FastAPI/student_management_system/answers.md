**FastAPI – Additional Questions and Answers:**



**1. What is CRUD in FastAPI?**

CRUD stands for Create, Read, Update, and Delete. These are the four basic operations used to manage data in an application.



**2. Why do we use the POST method for inserting data?**

We use the POST method to send new data to the server and create a new record. For example, adding a new student.



**3. Difference between PUT and PATCH**

\- PUT is used to update the complete record.

\- PATCH is used to update only specific fields of a record.



**4. What is the path parameter?**

A path parameter is a value passed through the URL to identify a specific resource. For example, "/students/1", where "1" is the student ID.



**5. What is the request body in FastAPI?**

The request body is the data sent by the client to the server. It is commonly used with POST and PUT methods to send student details in JSON format.



**6. Why do we use Pydantic models?**

Pydantic models are used for data validation and checking data types. They help ensure that the received data is in the correct format.



**7. What status code is returned for successful deletion?**

The HTTP status code 200 indicates successful deletion when the API returns a response message. Another commonly used code is 204 (No Content).



**8. How can we check whether a student exists before updating?**

We can check whether the student ID exists in the students dictionary or database. If the student exists, we update the details. Otherwise, we return a student-not-found message.



**9. What happens if duplicate IDs are inserted?**

Duplicate IDs can overwrite existing student records if we do not check them. We should check whether the ID already exists before inserting a new student.



**10. How does FastAPI automatically generate Swagger UI?**

FastAPI automatically generates API documentation using OpenAPI. We can access Swagger UI by opening "/docs" in the browser.

