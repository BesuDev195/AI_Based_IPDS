import React, { useState } from 'react';
import { User, Lock, Save, ShieldCheck, Mail, UserPlus, CheckCircle, AlertTriangle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { authApi } from '../api';

export default function ProfilePage() {
  const { user } = useAuth();
  
  // Profile Update State
  const [profileUsername, setProfileUsername] = useState(user?.username || '');
  const [profileEmail, setProfileEmail] = useState(user?.email || '');
  const [isUpdatingProfile, setIsUpdatingProfile] = useState(false);
  const [profileMessage, setProfileMessage] = useState(null);

  // Password Change State
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [isChangingPassword, setIsChangingPassword] = useState(false);
  const [passwordMessage, setPasswordMessage] = useState(null);

  // Add User State
  const [newUsername, setNewUsername] = useState('');
  const [newEmail, setNewEmail] = useState('');
  const [newUserPassword, setNewUserPassword] = useState('');
  const [newUserRole, setNewUserRole] = useState('ANALYST');
  const [isAddingUser, setIsAddingUser] = useState(false);
  const [addUserMessage, setAddUserMessage] = useState(null);

  const handleUpdateProfile = async (e) => {
    e.preventDefault();
    setIsUpdatingProfile(true);
    setProfileMessage(null);
    try {
      await authApi.updateProfile({ username: profileUsername, email: profileEmail });
      setProfileMessage({ type: 'success', text: 'Profile updated successfully.' });
    } catch (err) {
      setProfileMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to update profile.' });
    } finally {
      setIsUpdatingProfile(false);
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setIsChangingPassword(true);
    setPasswordMessage(null);
    try {
      await authApi.changePassword({ current_password: currentPassword, new_password: newPassword });
      setPasswordMessage({ type: 'success', text: 'Password changed successfully.' });
      setCurrentPassword('');
      setNewPassword('');
    } catch (err) {
      setPasswordMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to change password.' });
    } finally {
      setIsChangingPassword(false);
    }
  };

  const handleAddUser = async (e) => {
    e.preventDefault();
    setIsAddingUser(true);
    setAddUserMessage(null);
    try {
      await authApi.createUser({
        username: newUsername,
        email: newEmail,
        password: newUserPassword,
        role: newUserRole
      });
      setAddUserMessage({ type: 'success', text: `User ${newUsername} added successfully.` });
      setNewUsername('');
      setNewEmail('');
      setNewUserPassword('');
    } catch (err) {
      setAddUserMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to add user.' });
    } finally {
      setIsAddingUser(false);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex items-center space-x-3 mb-6">
        <div className="p-2.5 bg-red-950/40 text-red-500 rounded-xl border border-red-500/30 shadow-md shadow-red-950/30">
          <User className="w-6 h-6" />
        </div>
        <div>
          <h2 className="text-xl font-bold font-mono text-white tracking-wider">PROFILE SETTINGS</h2>
          <p className="text-sm text-neutral-400">Manage your account and system access</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Profile Update Form */}
        <div className="bg-neutral-900/80 border border-neutral-800 rounded-2xl p-6 shadow-md">
          <div className="flex items-center space-x-2 mb-6">
            <Mail className="w-5 h-5 text-red-400" />
            <h3 className="text-md font-bold text-neutral-200 font-mono">Personal Details</h3>
          </div>
          
          {profileMessage && (
            <div className={`p-3 mb-4 rounded-lg text-xs font-mono flex items-center space-x-2 ${
              profileMessage.type === 'success' ? 'bg-neutral-800 text-white border border-neutral-700' : 'bg-red-950/60 text-red-300 border border-red-800'
            }`}>
              {profileMessage.type === 'success' ? <CheckCircle className="w-4 h-4 text-emerald-400" /> : <AlertTriangle className="w-4 h-4 text-red-400" />}
              <span>{profileMessage.text}</span>
            </div>
          )}

          <form onSubmit={handleUpdateProfile} className="space-y-4">
            <div>
              <label className="block text-xs text-neutral-400 font-semibold mb-1 uppercase">Username</label>
              <input
                type="text"
                value={profileUsername}
                onChange={(e) => setProfileUsername(e.target.value)}
                required
                className="w-full bg-neutral-950 border border-neutral-700 text-white rounded-lg px-4 py-2.5 focus:border-red-500 focus:outline-none transition-colors"
              />
            </div>
            <div>
              <label className="block text-xs text-neutral-400 font-semibold mb-1 uppercase">Email Address</label>
              <input
                type="email"
                value={profileEmail}
                onChange={(e) => setProfileEmail(e.target.value)}
                required
                className="w-full bg-neutral-950 border border-neutral-700 text-white rounded-lg px-4 py-2.5 focus:border-red-500 focus:outline-none transition-colors"
              />
            </div>
            <button
              type="submit"
              disabled={isUpdatingProfile}
              className="mt-2 w-full py-2.5 bg-gradient-to-r from-red-600 to-rose-600 hover:from-red-500 hover:to-rose-500 text-white font-semibold rounded-lg shadow-md shadow-red-950/40 flex items-center justify-center space-x-2 transition-all disabled:opacity-50"
            >
              <Save className="w-4 h-4" />
              <span>{isUpdatingProfile ? 'Updating...' : 'Save Profile'}</span>
            </button>
          </form>
        </div>

        {/* Password Change Form */}
        <div className="bg-neutral-900/80 border border-neutral-800 rounded-2xl p-6 shadow-md">
          <div className="flex items-center space-x-2 mb-6">
            <Lock className="w-5 h-5 text-neutral-300" />
            <h3 className="text-md font-bold text-neutral-200 font-mono">Change Password</h3>
          </div>
          
          {passwordMessage && (
            <div className={`p-3 mb-4 rounded-lg text-xs font-mono flex items-center space-x-2 ${
              passwordMessage.type === 'success' ? 'bg-neutral-800 text-white border border-neutral-700' : 'bg-red-950/60 text-red-300 border border-red-800'
            }`}>
              {passwordMessage.type === 'success' ? <CheckCircle className="w-4 h-4 text-emerald-400" /> : <AlertTriangle className="w-4 h-4 text-red-400" />}
              <span>{passwordMessage.text}</span>
            </div>
          )}

          <form onSubmit={handleChangePassword} className="space-y-4">
            <div>
              <label className="block text-xs text-neutral-400 font-semibold mb-1 uppercase">Current Password</label>
              <input
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                required
                className="w-full bg-neutral-950 border border-neutral-700 text-white rounded-lg px-4 py-2.5 focus:border-red-500 focus:outline-none transition-colors"
              />
            </div>
            <div>
              <label className="block text-xs text-neutral-400 font-semibold mb-1 uppercase">New Password</label>
              <input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
                minLength={8}
                className="w-full bg-neutral-950 border border-neutral-700 text-white rounded-lg px-4 py-2.5 focus:border-red-500 focus:outline-none transition-colors"
              />
            </div>
            <button
              type="submit"
              disabled={isChangingPassword}
              className="mt-2 w-full py-2.5 bg-neutral-800 hover:bg-neutral-700 text-white font-semibold rounded-lg border border-neutral-700 flex items-center justify-center space-x-2 transition-colors disabled:opacity-50"
            >
              <ShieldCheck className="w-4 h-4 text-red-400" />
              <span>{isChangingPassword ? 'Changing...' : 'Update Password'}</span>
            </button>
          </form>
        </div>
      </div>

      {/* Add User Section (Sysadmin only) */}
      {user?.role === 'SYSADMIN' && (
        <div className="bg-neutral-900/80 border border-neutral-800 rounded-2xl p-6 shadow-md mt-6">
          <div className="flex items-center space-x-2 mb-6">
            <UserPlus className="w-5 h-5 text-red-500" />
            <h3 className="text-md font-bold text-neutral-200 font-mono">Create New User</h3>
          </div>
          
          {addUserMessage && (
            <div className={`p-3 mb-4 rounded-lg text-xs font-mono flex items-center space-x-2 ${
              addUserMessage.type === 'success' ? 'bg-neutral-800 text-white border border-neutral-700' : 'bg-red-950/60 text-red-300 border border-red-800'
            }`}>
              {addUserMessage.type === 'success' ? <CheckCircle className="w-4 h-4 text-emerald-400" /> : <AlertTriangle className="w-4 h-4 text-red-400" />}
              <span>{addUserMessage.text}</span>
            </div>
          )}

          <form onSubmit={handleAddUser} className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-neutral-400 font-semibold mb-1 uppercase">Username</label>
              <input
                type="text"
                value={newUsername}
                onChange={(e) => setNewUsername(e.target.value)}
                required
                className="w-full bg-neutral-950 border border-neutral-700 text-white rounded-lg px-4 py-2.5 focus:border-red-500 focus:outline-none transition-colors"
              />
            </div>
            <div>
              <label className="block text-xs text-neutral-400 font-semibold mb-1 uppercase">Email Address</label>
              <input
                type="email"
                value={newEmail}
                onChange={(e) => setNewEmail(e.target.value)}
                required
                className="w-full bg-neutral-950 border border-neutral-700 text-white rounded-lg px-4 py-2.5 focus:border-red-500 focus:outline-none transition-colors"
              />
            </div>
            <div>
              <label className="block text-xs text-neutral-400 font-semibold mb-1 uppercase">Password</label>
              <input
                type="password"
                value={newUserPassword}
                onChange={(e) => setNewUserPassword(e.target.value)}
                required
                minLength={8}
                className="w-full bg-neutral-950 border border-neutral-700 text-white rounded-lg px-4 py-2.5 focus:border-red-500 focus:outline-none transition-colors"
              />
            </div>
            <div>
              <label className="block text-xs text-neutral-400 font-semibold mb-1 uppercase">Role</label>
              <select
                value={newUserRole}
                onChange={(e) => setNewUserRole(e.target.value)}
                className="w-full bg-neutral-950 border border-neutral-700 text-white rounded-lg px-4 py-2.5 focus:border-red-500 focus:outline-none transition-colors"
              >
                <option value="ANALYST">ANALYST</option>
                <option value="SYSADMIN">SYSADMIN</option>
              </select>
            </div>
            <div className="md:col-span-2">
              <button
                type="submit"
                disabled={isAddingUser}
                className="mt-2 w-full py-2.5 bg-gradient-to-r from-red-600 to-rose-600 hover:from-red-500 hover:to-rose-500 text-white font-semibold rounded-lg shadow-md shadow-red-950/40 flex items-center justify-center space-x-2 transition-all disabled:opacity-50"
              >
                <UserPlus className="w-4 h-4" />
                <span>{isAddingUser ? 'Creating...' : 'Create Account'}</span>
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
