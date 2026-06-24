import os # Check existing directory inside the function of the data  
import shutil 
import uvicorn 
from fastapi import FastAPI, File, Form, Request, UploadFile,BackgroundTasks
from fastapi.responses import JSONResponse

app = FastAPI()
#urdf_pathproj = "static/URDF_projects/" # Get the file path URDF project 
urdf_pathproj = "/var/www/roboreactor/static/urdf/Project_URDF/" # Get the project generated into this main path 
urdfinter_path = urdf_pathproj+"urdf" #Getting the urdf inner path
#Delete the project name data 
def Deletedirectory_project(email,project_name,directory_path):
              print("Activate the function to delete ...")
              # 1. Delete global project mesh directory (directory_path is urdf_pathproj + project_name)
              if os.path.exists(directory_path):
                     print("Deleting global project directory... ", directory_path)
                     try:
                         shutil.rmtree(directory_path)
                     except Exception as e:
                         print(f"Error deleting global project directory: {e}")
              
              # 2. Delete global URDF file
              global_urdf = os.path.join(urdfinter_path, f"{project_name}.URDF")
              if os.path.exists(global_urdf):
                     print("Deleting global URDF file... ", global_urdf)
                     try:
                         os.remove(global_urdf)
                     except Exception as e:
                         print(f"Error deleting global URDF file: {e}")
                         
              # 3. Delete user-isolated project mesh directory
              user_project_dir = os.path.join(urdf_pathproj, email, project_name)
              if os.path.exists(user_project_dir):
                     print("Deleting user project directory... ", user_project_dir)
                     try:
                         shutil.rmtree(user_project_dir)
                     except Exception as e:
                         print(f"Error deleting user project directory: {e}")
                         
              # 4. Delete user-isolated URDF file
              user_urdf = os.path.join(urdf_pathproj, email, f"{project_name}.URDF")
              if os.path.exists(user_urdf):
                     print("Deleting user URDF file... ", user_urdf)
                     try:
                         os.remove(user_urdf)
                     except Exception as e:
                         print(f"Error deleting user URDF file: {e}")

@app.post("/delete_projectfile")
async def delete_projectfile(request: Request,background_tasks: BackgroundTasks): # Get the path file to delte 
           req_deleteproj = await request.json()  # Get the request json data 
           print("Project path delete: ",req_deleteproj)
           email = list(req_deleteproj)[0] 
           project_name = list(req_deleteproj.get(email))[0]  
           path_directory = req_deleteproj.get(email).get(project_name).get('path_file') #Get the project name 
           background_tasks.add_task(Deletedirectory_project,email,project_name,urdf_pathproj+project_name)
           return req_deleteproj

@app.post("/uploadfile")
async def upload_file(file: UploadFile = File(...),project_name: str = Form(...),email: str = Form(...)):
    try:
        contents = await file.read()
        print("Data contents: ",file.filename,project_name,email)
        
        # Ensure directories exist
        # 1. User-isolated directory
        user_project_dir = f"/var/www/roboreactor/static/urdf/Project_URDF/{email}/{project_name}"
        user_email_dir = f"/var/www/roboreactor/static/urdf/Project_URDF/{email}"
        # 2. Global directory
        global_project_dir = f"/var/www/roboreactor/static/urdf/Project_URDF/{project_name}"
        global_urdf_dir = f"/var/www/roboreactor/static/urdf/Project_URDF/urdf"
        
        for d in [user_project_dir, user_email_dir, global_project_dir, global_urdf_dir]:
            if not os.path.exists(d):
                os.makedirs(d, 0o777, exist_ok=True)
                try:
                    os.chmod(d, 0o777)
                except Exception as perm_err:
                    print(f"Error setting permissions on directory {d}: {perm_err}")

        list_noneed = ['config.json']
        if file.filename not in list_noneed:
            extension_meshes = ['part','stl']
            
            # Check if it is a mesh or URDF
            is_mesh = False
            filename_parts = file.filename.split(".")
            if len(filename_parts) > 1 and filename_parts[-1].lower() in extension_meshes:
                is_mesh = True
            
            if is_mesh:
                # Save to user-isolated project dir
                user_mesh_path = os.path.join(user_project_dir, file.filename)
                with open(user_mesh_path, "wb") as f:
                    f.write(contents)
                try:
                    os.chmod(user_mesh_path, 0o666)
                except Exception as perm_err:
                    print(f"Error setting permissions on user mesh: {perm_err}")
                
                # Save to global project dir
                global_mesh_path = os.path.join(global_project_dir, file.filename)
                with open(global_mesh_path, "wb") as f:
                    f.write(contents)
                try:
                    os.chmod(global_mesh_path, 0o666)
                except Exception as perm_err:
                    print(f"Error setting permissions on global mesh: {perm_err}")
                    
            else:
                # It is a URDF file (like robot.urdf)
                # Decode the content
                urdf_content_str = contents.decode("utf-8", errors="ignore")
                
                # 1. User-isolated URDF file: package:// -> ./
                user_urdf_content = urdf_content_str.replace("package://", "./")
                user_urdf_path = os.path.join(user_email_dir, f"{project_name}.URDF")
                with open(user_urdf_path, "w", encoding="utf-8") as f:
                    f.write(user_urdf_content)
                try:
                    os.chmod(user_urdf_path, 0o666)
                except Exception as perm_err:
                    print(f"Error setting permissions on user URDF: {perm_err}")
                
                # 2. Global URDF file: package:// -> ../{project_name}/
                global_urdf_content = urdf_content_str.replace("package://", f"../{project_name}/")
                global_urdf_path = os.path.join(global_urdf_dir, f"{project_name}.URDF")
                with open(global_urdf_path, "w", encoding="utf-8") as f:
                    f.write(global_urdf_content)
                try:
                    os.chmod(global_urdf_path, 0o666)
                except Exception as perm_err:
                    print(f"Error setting permissions on global URDF: {perm_err}")
                
                print(f"URDF files successfully written for {project_name}")
                
        return JSONResponse(content={"filename": file.filename,"project_name":project_name,"Account_email":email}, status_code=200)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

def Write_file_directorydata(email,project_name,File_Name,contents): # Create new directory and write the file of the URDF into the project directory 
         Path_listproject = os.listdir(urdf_pathproj) 
         #Generating the project list directory 
         print("Path file project: ",Path_listproject)          
         if email not in Path_listproject:
                         print("Write the account directory file data")
                         try:
                             print("Creating the directory of the account email") 
                             os.mkdir(urdf_pathproj,0o777) 
                             try:
                                 print("Create the new directory of project")
                                 os.mkdir(urdf_pathproj+project_name,0o777)
                                 print("Create new file to upload the project into the new directory ")
                                
                             except:
                                 print("This project directory has been created!")
                         except:
                             print("This directory has been created!")
                            
                             try:
                                 print("Create the new directory of project")
                                 os.mkdir(urdf_pathproj+project_name,0o777)
                                 print("Create new file to upload the project file into the new directory")
                             except:
                                 print("This project directory has been created!")

         if email in Path_listproject:
                          print("Create the new project inside check the project directory data")
                          try:
                                 print("Create the new directory of project")
                                 os.mkdir(urdf_pathproj+project_name,0o777)
                                 print("Create new file to uplod the new project file into the new directory") 
                          except:
                                print("This project directory has been created!")

 
if __name__ == "__main__":

    uvicorn.run(app, host="0.0.0.0", port=4695)

