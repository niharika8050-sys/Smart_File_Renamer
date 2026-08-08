from flask import Flask, render_template, request, jsonify
import os

app = Flask(__name__)


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")


# ==========================================
# SCAN FOLDER
# ==========================================

@app.route("/scan", methods=["POST"])
def scan_folder():

    data = request.get_json()

    folder_path = data.get("folder_path", "").strip()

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
        key=lambda x: x["name"].lower()
    )

    return jsonify({
        "success": True,
        "folder": folder_path,
        "files": files,
        "count": len(files)
    })


# ==========================================
# RENAME FILES
# ==========================================

@app.route("/rename", methods=["POST"])
def rename_files():

    data = request.get_json()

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
    # VALIDATE SELECTED FILES
    # ==========================================

    if not selected_files:

        return jsonify({
            "success": False,
            "message": "Please select at least one file."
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
    # GET ALL FILES IN FOLDER
    # ==========================================

    all_files = []

    for filename in os.listdir(folder_path):

        full_path = os.path.join(
            folder_path,
            filename
        )

        if os.path.isfile(full_path):
            all_files.append(filename)


    all_files.sort(key=str.lower)


    # ==========================================
    # VALIDATE SELECTED FILES
    # ==========================================

    available_files = set(all_files)

    invalid_files = [
        filename
        for filename in selected_files
        if filename not in available_files
    ]


    if invalid_files:

        return jsonify({
            "success": False,
            "message": (
                "Some selected files no longer exist "
                "in the folder."
            )
        })


    # ==========================================
    # CREATE RENAME PLAN
    # ==========================================

    rename_plan = []


    for index, old_name in enumerate(selected_files):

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


    # ==========================================
    # CHECK DUPLICATE NEW NAMES
    # ==========================================

    new_names = [
        new_name
        for old_name, new_name
        in rename_plan
    ]


    if len(new_names) != len(set(new_names)):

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

    old_names = set(all_files)


    for old_name, new_name in rename_plan:

        if (
            new_name != old_name
            and new_name in old_names
            and new_name not in selected_files
        ):

            return jsonify({
                "success": False,
                "message": (
                    f"Cannot rename because "
                    f"'{new_name}' already exists."
                )
            })


    # ==========================================
    # PERFORM RENAMING
    # ==========================================

    renamed_count = 0


    try:

        for old_name, new_name in rename_plan:

            old_path = os.path.join(
                folder_path,
                old_name
            )

            new_path = os.path.join(
                folder_path,
                new_name
            )


            if old_name != new_name:

                os.rename(
                    old_path,
                    new_path
                )


            renamed_count += 1


    except Exception as error:

        return jsonify({
            "success": False,
            "message": (
                f"Rename operation failed: {error}"
            )
        })


    # ==========================================
    # READ UPDATED FILE LIST
    # ==========================================

    updated_files = []


    for filename in os.listdir(folder_path):

        full_path = os.path.join(
            folder_path,
            filename
        )


        if os.path.isfile(full_path):

            updated_files.append({

                "name": filename,

                "extension":
                    os.path.splitext(
                        filename
                    )[1]

            })


    updated_files.sort(
        key=lambda x:
            x["name"].lower()
    )


    # ==========================================
    # RETURN RESULT
    # ==========================================

    return jsonify({

        "success": True,

        "message": (
            f"Successfully renamed "
            f"{renamed_count} selected file(s)."
        ),

        "files": updated_files,

        "count": len(updated_files)

    })

    # ------------------------------
    # Validate folder
    # ------------------------------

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


    # ------------------------------
    # Validate prefix
    # ------------------------------

    if not prefix:

        prefix = "file"


    # ------------------------------
    # Validate number
    # ------------------------------

    try:

        start_number = int(start_number)

        if start_number < 1:
            start_number = 1

    except (ValueError, TypeError):

        start_number = 1


    # ------------------------------
    # Get files
    # ------------------------------

    files = []

    for filename in os.listdir(folder_path):

        full_path = os.path.join(
            folder_path,
            filename
        )

        if os.path.isfile(full_path):

            files.append(filename)


    files.sort(key=str.lower)


    if not files:

        return jsonify({
            "success": False,
            "message": "No files found in the selected folder."
        })


    # ------------------------------
    # Create rename plan
    # ------------------------------

    rename_plan = []

    for index, old_name in enumerate(files):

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


    # ------------------------------
    # Check duplicate names
    # ------------------------------

    new_names = [
        new_name
        for old_name, new_name
        in rename_plan
    ]

    if len(new_names) != len(set(new_names)):

        return jsonify({
            "success": False,
            "message": "Rename operation would create duplicate file names."
        })


    # ------------------------------
    # Check existing conflicts
    # ------------------------------

    old_names = set(files)

    for old_name, new_name in rename_plan:

        if (
            new_name != old_name
            and new_name in old_names
        ):

            return jsonify({
                "success": False,
                "message": (
                    f"Cannot rename because "
                    f"'{new_name}' already exists."
                )
            })


    # ------------------------------
    # Perform renaming
    # ------------------------------

    renamed_files = []

    try:

        for old_name, new_name in rename_plan:

            old_path = os.path.join(
                folder_path,
                old_name
            )

            new_path = os.path.join(
                folder_path,
                new_name
            )

            if old_name != new_name:

                os.rename(
                    old_path,
                    new_path
                )

            renamed_files.append({
                "name": new_name,
                "extension": os.path.splitext(
                    new_name
                )[1]
            })


    except Exception as error:

        return jsonify({
            "success": False,
            "message": (
                f"Rename operation failed: {error}"
            )
        })


    # ------------------------------
    # Return result
    # ------------------------------

    renamed_files.sort(
        key=lambda x: x["name"].lower()
    )

    return jsonify({

        "success": True,

        "message": (
            f"Successfully renamed "
            f"{len(renamed_files)} file(s)."
        ),

        "files": renamed_files,

        "count": len(renamed_files)

    })


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(
        debug=True
    )