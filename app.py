from flask import Flask, render_template, request, jsonify
import os
import uuid


app = Flask(__name__)


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")


# ==========================================
# HELPER: GET FILES FROM FOLDER
# ==========================================

def get_files_from_folder(folder_path):
    """
    Return all files from the selected folder.
    """

    files = []

    for filename in os.listdir(folder_path):

        full_path = os.path.join(
            folder_path,
            filename
        )

        if os.path.isfile(full_path):

            files.append({
                "name": filename,
                "extension": os.path.splitext(filename)[1]
            })

    files.sort(
        key=lambda file: file["name"].lower()
    )

    return files


# ==========================================
# SCAN FOLDER
# ==========================================

@app.route("/scan", methods=["POST"])
def scan_folder():

    data = request.get_json(silent=True) or {}

    folder_path = data.get(
        "folder_path",
        ""
    ).strip()


    # ------------------------------------------
    # Validate folder path
    # ------------------------------------------

    if not folder_path:

        return jsonify({
            "success": False,
            "message": "Please enter a folder path."
        })


    if not os.path.exists(folder_path):

        return jsonify({
            "success": False,
            "message": "Folder does not exist."
        })


    if not os.path.isdir(folder_path):

        return jsonify({
            "success": False,
            "message": "The provided path is not a folder."
        })


    # ------------------------------------------
    # Read files
    # ------------------------------------------

    try:

        files = get_files_from_folder(
            folder_path
        )

    except PermissionError:

        return jsonify({
            "success": False,
            "message": "Permission denied. Cannot access this folder."
        })

    except OSError as error:

        return jsonify({
            "success": False,
            "message": f"Unable to read folder: {error}"
        })


    # ------------------------------------------
    # Empty folder
    # ------------------------------------------

    if not files:

        return jsonify({
            "success": False,
            "message": "No files found in the selected folder."
        })


    # ------------------------------------------
    # Return files
    # ------------------------------------------

    return jsonify({

        "success": True,

        "folder": folder_path,

        "files": files,

        "count": len(files)

    })


# ==========================================
# BUILD RENAME PLAN
# ==========================================

def create_rename_plan(
    selected_files,
    prefix,
    start_number
):

    rename_plan = []


    for index, old_name in enumerate(
        selected_files
    ):

        extension = os.path.splitext(
            old_name
        )[1]


        new_name = (
            f"{prefix}_{start_number + index}"
            f"{extension}"
        )


        rename_plan.append(
            (old_name, new_name)
        )


    return rename_plan


# ==========================================
# RENAME FILES
# ==========================================

@app.route("/rename", methods=["POST"])
def rename_files():

    data = request.get_json(
        silent=True
    ) or {}


    folder_path = data.get(
        "folder_path",
        ""
    ).strip()


    prefix = data.get(
        "prefix",
        "file"
    ).strip()


    start_number = data.get(
        "start_number",
        1
    )


    selected_files = data.get(
        "selected_files",
        []
    )


    # ==========================================
    # VALIDATE FOLDER
    # ==========================================

    if not folder_path:

        return jsonify({
            "success": False,
            "message": "Folder path is required."
        })


    if not os.path.exists(folder_path):

        return jsonify({
            "success": False,
            "message": "Folder does not exist."
        })


    if not os.path.isdir(folder_path):

        return jsonify({
            "success": False,
            "message": "The provided path is not a folder."
        })


    # ==========================================
    # VALIDATE PREFIX
    # ==========================================

    if not prefix:

        prefix = "file"


    # ==========================================
    # VALIDATE START NUMBER
    # ==========================================

    try:

        start_number = int(start_number)

        if start_number < 1:
            start_number = 1

    except (ValueError, TypeError):

        start_number = 1


    # ==========================================
    # VALIDATE SELECTED FILES
    # ==========================================

    if not isinstance(
        selected_files,
        list
    ):

        return jsonify({
            "success": False,
            "message": "Invalid selected files."
        })


    if not selected_files:

        return jsonify({
            "success": False,
            "message": "Please select at least one file."
        })


    # ==========================================
    # GET CURRENT FILES
    # ==========================================

    try:

        current_files = get_files_from_folder(
            folder_path
        )

    except PermissionError:

        return jsonify({
            "success": False,
            "message": "Permission denied. Cannot access this folder."
        })

    except OSError as error:

        return jsonify({
            "success": False,
            "message": f"Unable to read folder: {error}"
        })


    current_names = {
        file["name"]
        for file in current_files
    }


    # ==========================================
    # VALIDATE SELECTED FILES EXIST
    # ==========================================

    invalid_files = [
        filename
        for filename in selected_files
        if filename not in current_names
    ]


    if invalid_files:

        return jsonify({
            "success": False,
            "message": (
                "Some selected files no longer "
                "exist in the folder."
            )
        })


    # ==========================================
    # REMOVE DUPLICATE SELECTIONS
    # ==========================================

    selected_files = list(
        dict.fromkeys(selected_files)
    )


    # ==========================================
    # CREATE RENAME PLAN
    # ==========================================

    rename_plan = create_rename_plan(
        selected_files,
        prefix,
        start_number
    )


    # ==========================================
    # CHECK DUPLICATE NEW NAMES
    # ==========================================

    new_names = [
        new_name
        for old_name, new_name
        in rename_plan
    ]


    if len(new_names) != len(
        set(new_names)
    ):

        return jsonify({
            "success": False,
            "message": (
                "Rename operation would create "
                "duplicate file names."
            )
        })


    # ==========================================
    # CHECK EXISTING FILE CONFLICTS
    # ==========================================

    selected_set = set(
        selected_files
    )


    for old_name, new_name in rename_plan:

        if (
            new_name != old_name
            and new_name in current_names
            and new_name not in selected_set
        ):

            return jsonify({
                "success": False,
                "message": (
                    f"Cannot rename because "
                    f"'{new_name}' already exists."
                )
            })


    # ==========================================
    # FILTER FILES THAT ACTUALLY CHANGE
    # ==========================================

    files_to_rename = [
        (old_name, new_name)
        for old_name, new_name
        in rename_plan
        if old_name != new_name
    ]


    # ==========================================
    # TEMPORARY RENAME STRATEGY
    #
    # This prevents conflicts when one new
    # filename is another selected file's
    # current filename.
    # ==========================================

    temporary_files = []


    try:

        # --------------------------------------
        # STEP 1
        # Rename selected files to temporary
        # names.
        # --------------------------------------

        for old_name, new_name in files_to_rename:

            old_path = os.path.join(
                folder_path,
                old_name
            )


            temporary_name = (
                f".smart_renamer_temp_"
                f"{uuid.uuid4().hex}_"
                f"{old_name}"
            )


            temporary_path = os.path.join(
                folder_path,
                temporary_name
            )


            os.rename(
                old_path,
                temporary_path
            )


            temporary_files.append(
                (
                    temporary_name,
                    new_name
                )
            )


        # --------------------------------------
        # STEP 2
        # Rename temporary files to final names.
        # --------------------------------------

        for temporary_name, new_name in temporary_files:

            temporary_path = os.path.join(
                folder_path,
                temporary_name
            )


            new_path = os.path.join(
                folder_path,
                new_name
            )


            os.rename(
                temporary_path,
                new_path
            )


    except Exception as error:

        # --------------------------------------
        # Attempt rollback
        # --------------------------------------

        for temporary_name, new_name in reversed(
            temporary_files
        ):

            temporary_path = os.path.join(
                folder_path,
                temporary_name
            )


            original_name = None


            for old_name, planned_name in rename_plan:

                if planned_name == new_name:

                    original_name = old_name
                    break


            if original_name:

                original_path = os.path.join(
                    folder_path,
                    original_name
                )


                if os.path.exists(
                    temporary_path
                ):

                    try:

                        os.rename(
                            temporary_path,
                            original_path
                        )

                    except OSError:

                        pass


        return jsonify({
            "success": False,
            "message": (
                f"Rename operation failed: {error}"
            )
        })


    # ==========================================
    # READ UPDATED FILE LIST
    # ==========================================

    try:

        updated_files = get_files_from_folder(
            folder_path
        )

    except Exception as error:

        return jsonify({
            "success": False,
            "message": (
                "Files were renamed, but the "
                f"updated list could not be read: {error}"
            )
        })


    # ==========================================
    # RETURN SUCCESS
    # ==========================================

    renamed_count = len(
        files_to_rename
    )


    return jsonify({

        "success": True,

        "message": (
            f"Successfully renamed "
            f"{renamed_count} selected file(s)."
        ),

        "files": updated_files,

        "count": len(updated_files)

    })


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(
        debug=True
    )